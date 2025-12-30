"""
Graph API Router
Endpoints para visualización y exploración del grafo de conocimiento.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any, Optional
import os
from neo4j import GraphDatabase
from neo4j.exceptions import ServiceUnavailable, AuthError

from ..auth.dependencies import require_invitado

router = APIRouter(prefix="/graph", tags=["Graph Visualization"])

# Neo4j connection helper
def get_neo4j_driver():
    """Get Neo4j driver instance."""
    uri = os.getenv("NEO4J_URI", "bolt://neo4j:7687")
    username = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD", "neo4jpassword")
    
    try:
        driver = GraphDatabase.driver(uri, auth=(username, password))
        return driver
    except (ServiceUnavailable, AuthError) as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"No se pudo conectar a Neo4j: {str(e)}"
        )

@router.get("/overview")
async def get_graph_overview(limit: int = 50):
    """
    Retorna una vista simplificada del grafo global usando entidades de texto de PostgreSQL.
    Normaliza nombres para agrupar variantes (tildes, mayúsculas).
    
    Returns:
        - nodes: Lista de entidades más frecuentes de LightRAG (normalizadas)
        - edges: Lista de relaciones entre entidades 
    """
    import psycopg2
    from psycopg2.extras import RealDictCursor
    import unicodedata
    from collections import defaultdict
    
    def normalize_entity_name(name: str) -> str:
        """Normaliza nombre para agrupación (quita tildes, lowercase, trim)"""
        if not name:
            return ""
        # Quitar tildes/acentos
        normalized = unicodedata.normalize('NFD', name)
        normalized = ''.join(c for c in normalized if unicodedata.category(c) != 'Mn')
        # Lowercase para comparación
        normalized = normalized.lower()
        # Trim espacios múltiples
        normalized = ' '.join(normalized.split())
        return normalized
    
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "postgres"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            user=os.getenv("POSTGRES_USER", "ragadmin"),
            dbname=os.getenv("POSTGRES_DB", "ragdb"),
            password=os.getenv("POSTGRES_PASSWORD", "ragpassword"),
            cursor_factory=RealDictCursor
        )
        
        with conn.cursor() as cur:
            # Get all entities (more than limit to account for merging)
            cur.execute("""
                SELECT id, count, chunk_ids
                FROM lightrag_entity_chunks
                WHERE workspace = 'default'
                ORDER BY count DESC
                LIMIT %s
            """, (limit * 3,))  # Fetch 3x to account for duplicates
            
            entities = cur.fetchall()
            
            # Get hidden entities from visibility table
            cur.execute("""
                SELECT entity_name FROM entity_visibility WHERE is_hidden = TRUE
            """)
            hidden_entities = {row['entity_name'] for row in cur.fetchall()}
            
            # Group by normalized name and filter noise
            entity_groups = defaultdict(lambda: {"variants": [], "total_count": 0, "chunk_ids": set()})
            
            for entity in entities:
                entity_id = entity['id']
                
                # Skip if manually hidden
                if entity_id in hidden_entities:
                    continue
                
                # Auto-filter noise using SQL function
                cur.execute("SELECT should_auto_filter_entity(%s) as should_filter", (entity_id,))
                result = cur.fetchone()
                if result and result['should_filter']:
                    # Auto-add to hidden list for future
                    cur.execute("""
                        INSERT INTO entity_visibility (entity_name, is_hidden, hidden_reason)
                        VALUES (%s, TRUE, 'auto_filter')
                        ON CONFLICT (entity_name) DO NOTHING
                    """, (entity_id,))
                    continue
                
                normalized = normalize_entity_name(entity_id)
                
                entity_groups[normalized]["variants"].append({
                    "original": entity_id,
                    "count": entity['count']
                })
                entity_groups[normalized]["total_count"] += entity['count']
                
                # Merge chunk_ids
                if entity['chunk_ids']:
                    entity_groups[normalized]["chunk_ids"].update(entity['chunk_ids'])
            
            # Commit auto-filter insertions
            conn.commit()
            
            # Sort by total count and take top N
            sorted_groups = sorted(
                entity_groups.items(),
                key=lambda x: x[1]["total_count"],
                reverse=True
            )[:limit]
            
            # Build nodes using most frequent variant as display name
            nodes = []
            canonical_names = {}  # Map normalized -> canonical for edges
            
            for normalized, group_data in sorted_groups:
                # Choose most frequent variant as canonical display name
                canonical = max(group_data["variants"], key=lambda x: x["count"])["original"]
                canonical_names[normalized] = canonical
                
                nodes.append({
                    "id": canonical,  # Use canonical as ID
                    "name": canonical,
                    "labels": ["entity"],
                    "degree": group_data["total_count"],
                    "type": "entity",
                    "variants": [v["original"] for v in group_data["variants"]] if len(group_data["variants"]) > 1 else []
                })
            
            # Get relations (simplified - just use canonical names)
            entity_ids_set = {canonical_names[norm] for norm, _ in sorted_groups}
            
            cur.execute("""
                SELECT id, relation_pairs
                FROM lightrag_full_relations
                WHERE workspace = 'default'
            """)
            
            edges = []
            relations = cur.fetchall()
            
            for rel in relations:
                relation_id = rel['id']
                pairs = rel.get('relation_pairs', [])
                
                if isinstance(pairs, list):
                    for pair in pairs:
                        if isinstance(pair, list) and len(pair) >= 2:
                            # Normalize both source and target
                            source_norm = normalize_entity_name(pair[0])
                            target_norm = normalize_entity_name(pair[1])
                            
                            # Get canonical names
                            source_canonical = canonical_names.get(source_norm)
                            target_canonical = canonical_names.get(target_norm)
                            
                            # Only include if both are in top entities
                            if source_canonical and target_canonical and \
                               source_canonical in entity_ids_set and target_canonical in entity_ids_set:
                                edges.append({
                                    "source": source_canonical,
                                    "target": target_canonical,
                                    "relationship": relation_id,
                                    "source_name": source_canonical,
                                    "target_name": target_canonical
                                })
        
        conn.close()
        
        return {
            "nodes": nodes,
            "edges": edges,
            "total_nodes": len(nodes),
            "total_edges": len(edges)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al consultar el grafo: {str(e)}"
        )

@router.get("/entity/{entity_id}/documents")
async def get_entity_documents(entity_id: str):
    """
    Retorna los documentos que mencionan una entidad específica.
    
    Usa LightRAG PostgreSQL tables para mapear:
    entity_name -> lightrag_entity_chunks -> chunk_ids -> lightrag_doc_chunks -> file_path -> documents
    
    Args:
        entity_id: Nombre de la entidad (e.g., "AI Agents", "Colombia")
    
    Returns:
        Lista de documentos con metadata relevante
    """
    import psycopg2
    from psycopg2.extras import RealDictCursor
    
    # Now query PostgreSQL LightRAG tables
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "postgres"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            user=os.getenv("POSTGRES_USER", "ragadmin"),
            dbname=os.getenv("POSTGRES_DB", "ragdb"),
            password=os.getenv("POSTGRES_PASSWORD", "ragpassword"),
            cursor_factory=RealDictCursor
        )
        
        with conn.cursor() as cur:
            # Step 1: Find entity in lightrag_entity_chunks by name
            cur.execute("""
                SELECT chunk_ids
                FROM lightrag_entity_chunks
                WHERE id = %s AND workspace = 'default'
                LIMIT 1
            """, (entity_id,))
            
            entity_chunk = cur.fetchone()
            if not entity_chunk or not entity_chunk.get('chunk_ids'):
                conn.close()
                return {"documents": [], "total": 0}
            
            chunk_ids = entity_chunk['chunk_ids']  # This is a JSONB array
            
            # Step 2: Get file_paths from doc_chunks using chunk_ids
            cur.execute("""
                SELECT DISTINCT file_path
                FROM lightrag_doc_chunks
                WHERE id = ANY(%s) AND workspace = 'default'
            """, (chunk_ids,))
            
            file_paths = [row['file_path'] for row in cur.fetchall()]
            
            if not file_paths:
                conn.close()
                return {"documents": [], "total": 0}
            
            # Step 3: Map file_paths to documents table
            # file_path in chunks is just the filename, need to match against digital_object_path
            cur.execute("""
                SELECT doc_id, title, digital_object_path, created_at
                FROM documents
                WHERE digital_object_path LIKE ANY(%s)
                ORDER BY created_at DESC
                LIMIT 50
            """, ([f"%{fp}%" for fp in file_paths],))
            
            documents = []
            for row in cur.fetchall():
                documents.append({
                    "doc_id": str(row["doc_id"]),
                    "title": row["title"] or "Documento sin título",
                    "file_path": row["digital_object_path"],
                    "relationship": "mentions",  # Default relationship type
                    "created_at": row["created_at"].isoformat() if row["created_at"] else None
                })
        
        conn.close()
        
        return {
            "documents": documents,
            "total": len(documents)
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al consultar documentos de la entidad: {str(e)}"
        )

@router.get("/entity/{entity_id}/related")
async def get_entity_related_info(entity_id: str):
    """
    Retorna entidades co-relacionadas y tags de documentos relacionados.
    
    Args:
        entity_id: Nombre de la entidad
    
    Returns:
        - related_entities: Otras entidades que aparecen en los mismos documentos
        - tags: Keywords OCDE de los documentos relacionados
    """
    import psycopg2
    from psycopg2.extras import RealDictCursor
    
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "postgres"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            user=os.getenv("POSTGRES_USER", "ragadmin"),
            dbname=os.getenv("POSTGRES_DB", "ragdb"),
            password=os.getenv("POSTGRES_PASSWORD", "ragpassword"),
            cursor_factory=RealDictCursor
        )
        
        with conn.cursor() as cur:
            # Step 1: Get chunk_ids for this entity
            cur.execute("""
                SELECT chunk_ids
                FROM lightrag_entity_chunks
                WHERE id = %s AND workspace = 'default'
                LIMIT 1
            """, (entity_id,))
            
            entity_chunk = cur.fetchone()
            if not entity_chunk or not entity_chunk.get('chunk_ids'):
                conn.close()
                return {"related_entities": [], "tags": []}
            
            chunk_ids = entity_chunk['chunk_ids']
            chunk_ids_set = set(chunk_ids) if isinstance(chunk_ids, list) else set()
            
            # Step 2: Find co-related entities (Python-side processing)
            cur.execute("""
                SELECT id, count, chunk_ids
                FROM lightrag_entity_chunks
                WHERE workspace = 'default' AND id != %s
                ORDER BY count DESC
                LIMIT 100
            """, (entity_id,))
            
            related_entities = []
            for row in cur.fetchall():
                other_chunks = set(row['chunk_ids']) if isinstance(row['chunk_ids'], list) else set()
                overlap = len(chunk_ids_set & other_chunks)
                if overlap > 0:
                    related_entities.append({
                        "name": row["id"],
                        "frequency": row["count"],
                        "shared_docs": overlap
                    })
            
            # Sort by overlap and limit
            related_entities = sorted(related_entities, key=lambda x: x['shared_docs'], reverse=True)[:10]
            
            # Step 3: Get tags from related documents
            cur.execute("""
                SELECT DISTINCT file_path
                FROM lightrag_doc_chunks
                WHERE id = ANY(%s) AND workspace = 'default'
                LIMIT 10
            """, (chunk_ids,))
            
            file_paths = [row['file_path'] for row in cur.fetchall()]
            
            tags = []
            if file_paths:
                cur.execute("""
                    SELECT keywords_ocde
                    FROM documents
                    WHERE digital_object_path LIKE ANY(%s)
                      AND keywords_ocde IS NOT NULL
                    LIMIT 10
                """, ([f"%{fp}%" for fp in file_paths],))
                
                # Process JSONB keywords on Python side
                for row in cur.fetchall():
                    if row["keywords_ocde"]:
                        keywords = row["keywords_ocde"]
                        if isinstance(keywords, list):
                            tags.extend(keywords)
                
                # Get unique tags
                tags = list(set(tags))[:20]
        
        conn.close()
        
        return {
            "related_entities": related_entities,
            "tags": tags
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al consultar información relacionada: {str(e)}"
        )

@router.get("/document/{doc_id}")
async def get_document_graph(doc_id: str, depth: int = 1):
    """
    Retorna el sub-grafo centrado en un documento específico.
    
    Args:
        doc_id: ID del documento
        depth: Profundidad de búsqueda (1 o 2)
    
    Returns:
        - nodes: Nodos relacionados al documento
        - edges: Aristas del sub-grafo
        - entities: Lista de entidades mencionadas en el documento
    """
    driver = get_neo4j_driver()
    
    try:
        with driver.session() as session:
            if depth == 1:
                # Depth 1: Document -> Entities
                query = """
                MATCH (d)-[r]->(e)
                WHERE (d.doc_id = $doc_id OR d.id = $doc_id OR id(d) = toInteger($doc_id))
                  AND (e:__Entity__ OR e:entity)
                RETURN 
                    id(d) as doc_id,
                    coalesce(d.title, d.name, 'Document') as doc_name,
                    collect({
                        id: id(e),
                        name: coalesce(e.name, e.entity_name, 'Unknown'),
                        type: labels(e),
                        relationship: type(r)
                    }) as entities
                LIMIT 1
                """
            else:
                # Depth 2: Document -> Entities -> Other Documents
                query = """
                MATCH path = (d)-[r1]->(e)<-[r2]-(other)
                WHERE (d.doc_id = $doc_id OR d.id = $doc_id OR id(d) = toInteger($doc_id))
                  AND (e:__Entity__ OR e:entity)
                  AND id(d) <> id(other)
                RETURN 
                    id(d) as doc_id,
                    coalesce(d.title, d.name, 'Document') as doc_name,
                    collect(DISTINCT {
                        id: id(e),
                        name: coalesce(e.name, e.entity_name, 'Unknown'),
                        type: labels(e)
                    }) as entities,
                    collect(DISTINCT {
                        id: id(other),
                        name: coalesce(other.title, other.name, 'Related Document')
                    }) as related_docs
                LIMIT 1
                """
            
            result = session.run(query, doc_id=doc_id)
            record = result.single()
            
            if not record:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail=f"Documento {doc_id} no encontrado en el grafo"
                )
            
            # Build response
            nodes = []
            edges = []
            
            # Add document node
            nodes.append({
                "id": str(record["doc_id"]),
                "name": record["doc_name"],
                "type": "document"
            })
            
            # Add entity nodes and edges
            entities_data = record["entities"]
            for entity in entities_data:
                nodes.append({
                    "id": str(entity["id"]),
                    "name": entity["name"],
                    "type": "entity",
                    "labels": entity.get("type", [])
                })
                
                edges.append({
                    "source": str(record["doc_id"]),
                    "target": str(entity["id"]),
                    "relationship": entity.get("relationship", "MENTIONS")
                })
            
            # Add related documents if depth=2
            if depth == 2 and "related_docs" in record:
                for related in record["related_docs"]:
                    nodes.append({
                        "id": str(related["id"]),
                        "name": related["name"],
                        "type": "document"
                    })
            
            return {
                "nodes": nodes,
                "edges": edges,
                "entities": [{"id": str(e["id"]), "name": e["name"]} for e in entities_data],
                "total_nodes": len(nodes),
                "total_edges": len(edges)
            }
            
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al consultar el sub-grafo: {str(e)}"
        )
    finally:
        driver.close()

@router.get("/entities/top")
async def get_top_entities(limit: int = 20):
    """
    Retorna las entidades más frecuentes del grafo.
    Útil para nubes de palabras, filtros rápidos, o análisis de tendencias.
    
    Returns:
        Lista de entidades con su frecuencia de aparición
    """
    driver = get_neo4j_driver()
    
    try:
        with driver.session() as session:
            query = """
            MATCH (e:default)
            WITH e, COUNT { (e)--() } as frequency
            WHERE frequency > 0
            RETURN 
                id(e) as id,
                coalesce(e.entity_id, e.description, 'Unknown') as name,
                labels(e) as type,
                frequency
            ORDER BY frequency DESC
            LIMIT $limit
            """
            
            result = session.run(query, limit=limit)
            entities = []
            
            for record in result:
                entities.append({
                    "id": str(record["id"]),
                    "name": record["name"],
                    "type": record["type"],
                    "frequency": record["frequency"]
                })
            
            return {
                "entities": entities,
                "total": len(entities)
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al consultar entidades: {str(e)}"
        )
    finally:
        driver.close()

@router.get("/stats")
async def get_graph_stats():
    """
    Retorna estadísticas generales del grafo de conocimiento.
    
    Returns:
        - total_nodes: Total de nodos en el grafo
        - total_relationships: Total de relaciones
        - entity_types: Distribución de tipos de entidades
    """
    driver = get_neo4j_driver()
    
    try:
        with driver.session() as session:
            # Count total nodes
            nodes_query = "MATCH (n) RETURN count(n) as total"
            nodes_result = session.run(nodes_query)
            total_nodes = nodes_result.single()["total"]
            
            # Count total relationships
            rels_query = "MATCH ()-[r]->() RETURN count(r) as total"
            rels_result = session.run(rels_query)
            total_relationships = rels_result.single()["total"]
            
            # Get label distribution
            labels_query = """
            MATCH (n)
            WHERE n:__Entity__ OR n:entity
            RETURN labels(n) as label, count(*) as count
            ORDER BY count DESC
            """
            labels_result = session.run(labels_query)
            entity_types = [
                {"type": record["label"], "count": record["count"]}
                for record in labels_result
            ]
            
            return {
                "total_nodes": total_nodes,
                "total_relationships": total_relationships,
                "entity_types": entity_types
            }
            
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al obtener estadísticas: {str(e)}"
        )
    finally:
        driver.close()

@router.post("/entity/{entity_id}/hide")
async def hide_entity(entity_id: str, reason: str = "manual"):
    """
    Oculta una entidad del grafo (curator action).
    
    Args:
        entity_id: Nombre de la entidad
        reason: Razón (manual, spam, noise, etc.)
    """
    import psycopg2
    from psycopg2.extras import RealDictCursor
    
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "postgres"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            user=os.getenv("POSTGRES_USER", "ragadmin"),
            dbname=os.getenv("POSTGRES_DB", "ragdb"),
            password=os.getenv("POSTGRES_PASSWORD", "ragpassword"),
            cursor_factory=RealDictCursor
        )
        
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO entity_visibility (entity_name, is_hidden, hidden_reason)
                VALUES (%s, TRUE, %s)
                ON CONFLICT (entity_name)
                DO UPDATE SET is_hidden = TRUE, hidden_reason = %s, updated_at = NOW()
            """, (entity_id, reason, reason))
            
            conn.commit()
        
        conn.close()
        
        return {"success": True, "message": f"Entity '{entity_id}' hidden"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error hiding entity: {str(e)}"
        )

@router.post("/entity/{entity_id}/show")
async def show_entity(entity_id: str):
    """
    Muestra una entidad previamente oculta (curator action).
    """
    import psycopg2
    from psycopg2.extras import RealDictCursor
    
    try:
        conn = psycopg2.connect(
            host=os.getenv("POSTGRES_HOST", "postgres"),
            port=os.getenv("POSTGRES_PORT", "5432"),
            user=os.getenv("POSTGRES_USER", "ragadmin"),
            dbname=os.getenv("POSTGRES_DB", "ragdb"),
            password=os.getenv("POSTGRES_PASSWORD", "ragpassword"),
            cursor_factory=RealDictCursor
        )
        
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO entity_visibility (entity_name, is_hidden, hidden_reason)
                VALUES (%s, FALSE, 'manual_show')
                ON CONFLICT (entity_name)
                DO UPDATE SET is_hidden = FALSE, hidden_reason = 'manual_show', updated_at = NOW()
            """, (entity_id,))
            
            conn.commit()
        
        conn.close()
        
        return {"success": True, "message": f"Entity '{entity_id}' shown"}
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error showing entity: {str(e)}"
        )
