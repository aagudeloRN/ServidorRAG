import psycopg2.extras
from fastapi import APIRouter, Depends, HTTPException
from typing import List

from ..core.database import get_db_connection
from ..auth import get_optional_user, require_admin
from ..schemas.projects import ProjectCreate, ProjectUpdate, ProjectResponse, AssignDocumentsRequest

router = APIRouter(prefix="/projects", tags=["projects"])

@router.post("", response_model=ProjectResponse)
async def create_project(project: ProjectCreate, current_user: dict = Depends(require_admin)):
    """Create a new project/domain."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Check for generic errors or duplicate name violations
            try:
                cur.execute("""
                    INSERT INTO projects (name, description)
                    VALUES (%s, %s)
                    RETURNING id, name, description, created_at, updated_at
                """, (project.name, project.description))
                conn.commit()
                row = cur.fetchone()
                return ProjectResponse(
                    id=str(row[0]),
                    name=row[1],
                    description=row[2],
                    created_at=row[3],
                    updated_at=row[4]
                )
            except psycopg2.errors.UniqueViolation:
                conn.rollback()
                raise HTTPException(status_code=400, detail="Project name already exists")
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("", response_model=List[ProjectResponse])
async def list_projects(current_user: dict = Depends(get_optional_user)):
    """List all projects."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, description, created_at, updated_at
                FROM projects
                ORDER BY created_at DESC
            """)
            rows = cur.fetchall()
            return [
                ProjectResponse(
                    id=str(row[0]),
                    name=row[1],
                    description=row[2],
                    created_at=row[3],
                    updated_at=row[4]
                ) for row in rows
            ]
    finally:
        conn.close()

@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(project_id: str, current_user: dict = Depends(get_optional_user)):
    """Get project details."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT id, name, description, created_at, updated_at
                FROM projects
                WHERE id = %s
            """, (project_id,))
            row = cur.fetchone()
            if not row:
                raise HTTPException(status_code=404, detail="Project not found")
            return ProjectResponse(
                id=str(row[0]),
                name=row[1],
                description=row[2],
                created_at=row[3],
                updated_at=row[4]
            )
    finally:
        conn.close()

@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(project_id: str, updates: ProjectUpdate, current_user: dict = Depends(require_admin)):
    """Update a project."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Check existence
            cur.execute("SELECT id FROM projects WHERE id = %s", (project_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Project not found")

            # Build query
            set_clauses = []
            params = []
            if updates.name is not None:
                set_clauses.append("name = %s")
                params.append(updates.name)
            if updates.description is not None:
                set_clauses.append("description = %s")
                params.append(updates.description)
            
            if not set_clauses:
                raise HTTPException(status_code=400, detail="No fields to update")
            
            set_clauses.append("updated_at = NOW()")
            params.append(project_id)

            cur.execute(f"""
                UPDATE projects
                SET {', '.join(set_clauses)}
                WHERE id = %s
                RETURNING id, name, description, created_at, updated_at
            """, tuple(params))
            
            conn.commit()
            row = cur.fetchone()
            return ProjectResponse(
                id=str(row[0]),
                name=row[1],
                description=row[2],
                created_at=row[3],
                updated_at=row[4]
            )
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.delete("/{project_id}")
async def delete_project(project_id: str, current_user: dict = Depends(require_admin)):
    """Delete a project."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM projects WHERE id = %s RETURNING id", (project_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Project not found")
            conn.commit()
            return {"message": "Project deleted"}
    finally:
        conn.close()

@router.post("/{project_id}/documents")
async def assign_documents(project_id: str, payload: AssignDocumentsRequest, current_user: dict = Depends(require_admin)):
    """Assign documents to a project."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            # Verify project exists
            cur.execute("SELECT id FROM projects WHERE id = %s", (project_id,))
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Project not found")

            # Assign docs
            values = [(project_id, doc_id) for doc_id in payload.doc_ids]
            psycopg2.extras.execute_values(
                cur,
                "INSERT INTO document_projects (project_id, doc_id) VALUES %s ON CONFLICT DO NOTHING",
                values
            )
            conn.commit()
            return {"message": f"Assigned {len(values)} documents to project"}
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        # Check for FK violation (doc not found)
        if "foreign key constraint" in str(e).lower():
             raise HTTPException(status_code=400, detail="One or more document IDs are invalid")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        conn.close()

@router.get("/{project_id}/documents")
async def get_project_documents(project_id: str, current_user: dict = Depends(get_optional_user)):
    """List documents in a project."""
    conn = get_db_connection()
    try:
        with conn.cursor(cursor_factory=psycopg2.extras.DictCursor) as cur:
            cur.execute("""
                SELECT d.doc_id, d.title, d.curation_status, d.created_at, dp.assigned_at
                FROM documents d
                JOIN document_projects dp ON d.doc_id = dp.doc_id
                WHERE dp.project_id = %s
                ORDER BY dp.assigned_at DESC
            """, (project_id,))
            rows = cur.fetchall()
            return [
                {
                    "doc_id": row[0],
                    "title": row[1],
                    "curation_status": row[2],
                    "created_at": row[3],
                    "assigned_at": row[4]
                } for row in rows
            ]
    finally:
        conn.close()

@router.delete("/{project_id}/documents/{doc_id}")
async def unassign_document(project_id: str, doc_id: str, current_user: dict = Depends(require_admin)):
    """Remove a document from a project."""
    conn = get_db_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "DELETE FROM document_projects WHERE project_id = %s AND doc_id = %s RETURNING doc_id",
                (project_id, doc_id)
            )
            if not cur.fetchone():
                raise HTTPException(status_code=404, detail="Assignment not found")
            conn.commit()
            return {"message": "Document removed from project"}
    finally:
        conn.close()
