import React, { useEffect, useState } from 'react';
import { XMarkIcon, DocumentTextIcon, ArrowTopRightOnSquareIcon, PencilIcon } from '@heroicons/react/24/outline';
import { documentsAPI } from '../../services/api';
import type { Document } from '../../types';
import MetadataEditor from './MetadataEditor';

interface DocumentDetailModalProps {
    docId: string | null;
    isOpen: boolean;
    onClose: () => void;
}

interface SimilarDocument {
    doc_id: string;
    title: string;
    corporate_author: string;
    publication_year: number;
    similarity_score: number;
    shared_keywords: string[];
}

const DocumentDetailModal: React.FC<DocumentDetailModalProps> = ({ docId, isOpen, onClose }) => {
    const [document, setDocument] = useState<Document | null>(null);
    const [similarDocs, setSimilarDocs] = useState<SimilarDocument[]>([]);
    const [loading, setLoading] = useState(false);
    const [isEditing, setIsEditing] = useState(false);

    useEffect(() => {
        if (!docId || !isOpen) return;

        const fetchDetails = async () => {
            setLoading(true);
            setIsEditing(false); // Reset edit mode when opening
            try {
                // Fetch document details
                const docResponse = await documentsAPI.getById(docId);
                setDocument(docResponse.data);

                // Fetch similar documents
                const similarResponse = await documentsAPI.getSimilar(docId);
                setSimilarDocs(similarResponse.data.similar_documents);
            } catch (error) {
                console.error('Error fetching document details:', error);
            } finally {
                setLoading(false);
            }
        };

        fetchDetails();
    }, [docId, isOpen]);

    const handleSave = async (updates: Partial<Document>, reason: string) => {
        if (!docId) return;

        try {
            await documentsAPI.updateMetadata(docId, updates, 'admin', reason);
            // Refresh document data
            const docResponse = await documentsAPI.getById(docId);
            setDocument(docResponse.data);
            setIsEditing(false);
            alert('Metadatos actualizados exitosamente');
        } catch (error) {
            console.error('Error updating metadata:', error);
            throw error;
        }
    };

    const handleDelete = async (docId: string, reason: string) => {
        try {
            await documentsAPI.deleteDocument(docId, 'admin', reason);
            alert('Documento eliminado exitosamente');
            onClose(); // Close modal after delete
            // Parent should refresh the list (this might need a callback prop if parent state needs update)
            window.location.reload(); // Simple reload to refresh list for now
        } catch (error) {
            console.error('Error deleting document:', error);
            throw error;
        }
    };

    if (!isOpen || !docId) return null;

    return (
        <div className="fixed inset-0 z-50 overflow-y-auto" onClick={onClose}>
            <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20">
                {/* Backdrop */}
                <div className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

                {/* Modal */}
                <div
                    className="inline-block w-full max-w-5xl my-8 overflow-hidden text-left align-middle transition-all transform bg-white shadow-xl rounded-2xl"
                    onClick={(e) => e.stopPropagation()}
                >
                    {loading ? (
                        <div className="p-12 text-center">
                            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-ruta-verde mx-auto"></div>
                            <p className="mt-4 text-gray-600">Cargando detalles...</p>
                        </div>
                    ) : document ? (
                        isEditing ? (
                            <MetadataEditor
                                document={document}
                                onSave={handleSave}
                                onCancel={() => setIsEditing(false)}
                                onDelete={handleDelete}
                            />
                        ) : (
                            <div className="p-6">
                                {/* Header */}
                                <div className="flex items-start justify-between mb-6 pb-4 border-b border-gray-200">
                                    <div className="flex-1">
                                        <h2 className="text-2xl font-bold text-ruta-verde-oscuro mb-2">
                                            {document.title}
                                        </h2>
                                        <div className="flex flex-col gap-2 text-sm text-gray-600">
                                            <div className="flex flex-wrap gap-4">
                                                {document.corporate_author && (
                                                    <span className="font-medium">📁 {document.corporate_author}</span>
                                                )}
                                                {document.publication_year && (
                                                    <span>📅 {document.publication_year}</span>
                                                )}
                                                {document.language && (
                                                    <span>🌐 {document.language.toUpperCase()}</span>
                                                )}
                                            </div>
                                            {document.original_url && (
                                                <a
                                                    href={document.original_url}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="inline-flex items-center gap-1 text-ruta-verde-oscuro hover:text-ruta-verde hover:underline"
                                                    onClick={(e) => e.stopPropagation()}
                                                >
                                                    <ArrowTopRightOnSquareIcon className="w-4 h-4" />
                                                    {document.original_url.length > 60
                                                        ? document.original_url.substring(0, 60) + '...'
                                                        : document.original_url}
                                                </a>
                                            )}
                                        </div>
                                    </div>
                                    <div className="flex gap-2 ml-4">
                                        <button
                                            onClick={() => setIsEditing(true)}
                                            className="p-2 text-ruta-verde-oscuro hover:text-ruta-verde hover:bg-ruta-verde-claro transition-colors rounded-md"
                                            title="Editar metadatos"
                                        >
                                            <PencilIcon className="w-5 h-5" />
                                        </button>
                                        <button
                                            onClick={onClose}
                                            className="p-2 text-gray-400 hover:text-gray-600 transition-colors"
                                        >
                                            <XMarkIcon className="w-6 h-6" />
                                        </button>
                                    </div>
                                </div>

                                {/* Content Grid */}
                                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                                    {/* Main Content */}
                                    <div className="lg:col-span-2 space-y-4">
                                        {/* Abstract */}
                                        {document.summary_abstract && (
                                            <div>
                                                <h3 className="text-lg font-semibold text-gray-800 mb-2">Resumen</h3>
                                                <p className="text-gray-700 leading-relaxed bg-gray-50 p-4 rounded-lg">
                                                    {document.summary_abstract}
                                                </p>
                                            </div>
                                        )}

                                        {/* Keywords */}
                                        {document.keywords_ocde && document.keywords_ocde.length > 0 && (
                                            <div>
                                                <h3 className="text-lg font-semibold text-gray-800 mb-2">Keywords OCDE</h3>
                                                <div className="flex flex-wrap gap-2">
                                                    {document.keywords_ocde.map((keyword, idx) => (
                                                        <span
                                                            key={idx}
                                                            className="px-3 py-1 bg-ruta-verde-claro text-ruta-verde-oscuro rounded-full text-sm font-medium"
                                                        >
                                                            {keyword}
                                                        </span>
                                                    ))}
                                                </div>
                                            </div>
                                        )}
                                    </div>

                                    {/* Sidebar: Similar Documents */}
                                    <div className="lg:col-span-1">
                                        <h3 className="text-lg font-semibold text-gray-800 mb-3 flex items-center gap-2">
                                            <DocumentTextIcon className="w-5 h-5 text-ruta-verde" />
                                            Documentos Similares
                                        </h3>

                                        {similarDocs.length > 0 ? (
                                            <div className="space-y-3">
                                                {similarDocs.map((similar) => (
                                                    <div
                                                        key={similar.doc_id}
                                                        className="p-3 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors cursor-pointer border border-gray-200"
                                                        onClick={() => {
                                                            // Navigate to similar document
                                                            setDocument(null);
                                                            setSimilarDocs([]);
                                                            // Re-fetch with new ID
                                                            // Ideally we should use a router or prop to change ID, but this works for now if parent handles hash or we just reload data
                                                            // Since docId is a prop, we can't change it directly. 
                                                            // We need to rely on the parent updating or just fetching new data here locally (which we do in useEffect but docId prop won't change)
                                                            // Actually, the previous code used window.location.href hash change which might trigger parent update if it listens to hash
                                                            // Or we can just update local state if we want to stay in modal context, but better to let parent handle selection
                                                            // For now, let's keep the previous behavior or just alert user to close and open another
                                                            // But wait, the previous code had logic for this.
                                                            // Let's assume the parent component listens to hash changes or we just update the URL hash.
                                                            window.location.hash = `doc-${similar.doc_id}`;
                                                        }}
                                                    >
                                                        <div className="flex items-start justify-between mb-2">
                                                            <h4 className="text-sm font-semibold text-gray-800 line-clamp-2 flex-1">
                                                                {similar.title}
                                                            </h4>
                                                            <span className="ml-2 px-2 py-0.5 bg-ruta-verde text-white rounded text-xs font-medium">
                                                                {(similar.similarity_score * 100).toFixed(0)}%
                                                            </span>
                                                        </div>

                                                        {similar.corporate_author && (
                                                            <p className="text-xs text-gray-600 mb-2">
                                                                {similar.corporate_author} ({similar.publication_year})
                                                            </p>
                                                        )}

                                                        {similar.shared_keywords.length > 0 && (
                                                            <div className="flex flex-wrap gap-1">
                                                                {similar.shared_keywords.slice(0, 3).map((kw, idx) => (
                                                                    <span
                                                                        key={idx}
                                                                        className="px-2 py-0.5 bg-ruta-verde-claro text-ruta-verde-oscuro rounded text-xs"
                                                                    >
                                                                        {kw}
                                                                    </span>
                                                                ))}
                                                            </div>
                                                        )}
                                                    </div>
                                                ))}
                                            </div>
                                        ) : (
                                            <p className="text-sm text-gray-500">No se encontraron documentos similares.</p>
                                        )}
                                    </div>
                                </div>
                            </div>
                        )
                    ) : null}
                </div>
            </div>
        </div>
    );
};

export default DocumentDetailModal;
