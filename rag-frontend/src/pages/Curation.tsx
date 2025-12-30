import React, { useEffect, useState } from 'react';
import { useAuth } from '../contexts/AuthContext';
import { documentsAPI } from '../services/api';
import type { Document } from '../types';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import DocumentDetailModal from '../components/documents/DocumentDetailModal';
import GraphExplorer from './GraphExplorer';
import {
    DocumentTextIcon,
    CheckCircleIcon,
    XCircleIcon,
    ClockIcon,
    ListBulletIcon,
    CircleStackIcon
} from '@heroicons/react/24/outline';

const Curation: React.FC = () => {
    const { user } = useAuth();
    const [documents, setDocuments] = useState<Document[]>([]);
    const [loading, setLoading] = useState(true);
    const [filter, setFilter] = useState<string>('all');
    const [selectedDocId, setSelectedDocId] = useState<string | null>(null);
    const [activeTab, setActiveTab] = useState<'lista' | 'galaxia'>('lista');

    useEffect(() => {
        loadDocuments();
    }, [filter]);

    const loadDocuments = async () => {
        try {
            setLoading(true);
            const response = await documentsAPI.getAll(filter === 'all' ? undefined : filter);
            setDocuments(response.data);
        } catch (error) {
            console.error('Error loading documents:', error);
        } finally {
            setLoading(false);
        }
    };

    const handleStatusChange = async (docId: string, status: string, notes?: string) => {
        try {
            await documentsAPI.updateStatus(docId, status, notes);
            loadDocuments();
        } catch (error) {
            console.error('Error updating status:', error);
        }
    };

    const getStatusBadge = (status: string) => {
        const badges = {
            pendiente: 'bg-yellow-100 text-yellow-800',
            en_revision: 'bg-blue-100 text-blue-800',
            validado: 'bg-green-100 text-green-800',
            rechazado: 'bg-red-100 text-red-800',
        };
        return badges[status as keyof typeof badges] || 'bg-gray-100 text-gray-800';
    };

    return (
        <div className="space-y-6">
            <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between">
                    <h1 className="text-3xl font-bold text-ruta-verde-oscuro">
                        Repositorio de Documentos
                    </h1>
                    <div className="text-sm text-gray-600">
                        {documents.length} documentos
                    </div>
                </div>
                <p className="text-gray-600 max-w-3xl">
                    Explora y gestiona la base de conocimiento del sistema.
                    {user?.role === 'admin'
                        ? ' Como administrador, puedes validar documentos pendientes, editar metadata y gestionar el ciclo de vida de la información.'
                        : ' Puedes buscar y visualizar los documentos disponibles en el sistema.'}
                </p>
            </div>

            {/* Tabs Navigation */}
            <div className="border-b border-gray-200 mb-6">
                <nav className="-mb-px flex space-x-8">
                    <button
                        onClick={() => setActiveTab('lista')}
                        className={`
                            flex items-center gap-2 py-4 px-1 border-b-2 font-medium text-sm transition-colors
                            ${activeTab === 'lista'
                                ? 'border-ruta-verde text-ruta-verde-oscuro'
                                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'}
                        `}
                    >
                        <ListBulletIcon className="w-5 h-5" />
                        Lista de Documentos
                    </button>
                    <button
                        onClick={() => setActiveTab('galaxia')}
                        className={`
                            flex items-center gap-2 py-4 px-1 border-b-2 font-medium text-sm transition-colors
                            ${activeTab === 'galaxia'
                                ? 'border-ruta-verde text-ruta-verde-oscuro'
                                : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'}
                        `}
                    >
                        <CircleStackIcon className="w-5 h-5" />
                        Galaxia de Conocimiento
                    </button>
                </nav>
            </div>

            {/* Tab Content: Lista */}
            {activeTab === 'lista' && (
                <>
                    {/* Filters */}
                    <Card>
                        <div className="flex gap-2">
                            {['all', 'pendiente', 'en_revision', 'validado', 'rechazado'].map((status) => (
                                <button
                                    key={status}
                                    onClick={() => setFilter(status)}
                                    className={`
                px-4 py-2 rounded-lg transition-colors
                ${filter === status
                                            ? 'bg-ruta-verde text-ruta-verde-oscuro'
                                            : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                                        }
              `}
                                >
                                    {status === 'all' ? 'Todos' : status}
                                </button>
                            ))}
                        </div>
                    </Card>

                    {/* Documents List */}
                    {loading ? (
                        <Card>
                            <div className="text-center py-8 text-gray-500">
                                Cargando documentos...
                            </div>
                        </Card>
                    ) : (
                        <div className="grid gap-4">
                            {documents.map((doc) => (
                                <Card key={doc.doc_id} className="hover:shadow-lg transition-shadow">
                                    <div
                                        className="cursor-pointer"
                                        onClick={() => setSelectedDocId(doc.doc_id)}
                                    >
                                        <div className="flex items-start justify-between">
                                            <div className="flex-1">
                                                <div className="flex items-center gap-3 mb-2">
                                                    <DocumentTextIcon className="w-6 h-6 text-ruta-azul" />
                                                    <h3 className="text-lg font-semibold text-ruta-verde-oscuro">
                                                        {doc.title}
                                                    </h3>
                                                    <span className={`px-2 py-1 text-xs rounded-full ${getStatusBadge(doc.curation_status)}`}>
                                                        {doc.curation_status}
                                                    </span>
                                                </div>

                                                {doc.corporate_author && (
                                                    <p className="text-sm text-gray-600 mb-2">
                                                        {doc.corporate_author}
                                                    </p>
                                                )}

                                                <p className="text-sm text-gray-700 line-clamp-2">
                                                    {doc.summary_abstract}
                                                </p>

                                                {/* Keywords Badges */}
                                                {doc.keywords_ocde && doc.keywords_ocde.length > 0 && (
                                                    <div className="flex flex-wrap gap-1 mt-3">
                                                        {doc.keywords_ocde.slice(0, 5).map((keyword, idx) => (
                                                            <span
                                                                key={idx}
                                                                className="px-2 py-0.5 bg-ruta-verde-claro text-ruta-verde-oscuro rounded-full text-xs font-medium"
                                                            >
                                                                {keyword}
                                                            </span>
                                                        ))}
                                                        {doc.keywords_ocde.length > 5 && (
                                                            <span className="px-2 py-0.5 text-xs text-gray-500">
                                                                +{doc.keywords_ocde.length - 5} más
                                                            </span>
                                                        )}
                                                    </div>
                                                )}

                                                <div className="flex items-center gap-4 mt-3 text-xs text-gray-500">
                                                    <span>Año: {doc.publication_year || 'N/A'}</span>
                                                    {doc.curated_by && (
                                                        <>
                                                            <span>•</span>
                                                            <span>Curado por: {doc.curated_by}</span>
                                                        </>
                                                    )}
                                                </div>
                                            </div>

                                            {/* Actions */}
                                            {user?.role === 'admin' && (
                                                <div className="flex flex-col gap-2 ml-4">
                                                    {doc.curation_status === 'en_revision' && (
                                                        <>
                                                            <Button
                                                                size="sm"
                                                                variant="primary"
                                                                onClick={() => handleStatusChange(doc.doc_id, 'validado')}
                                                                className="flex items-center gap-1"
                                                            >
                                                                <CheckCircleIcon className="w-4 h-4" />
                                                                Validar
                                                            </Button>
                                                            <Button
                                                                size="sm"
                                                                variant="danger"
                                                                onClick={() => handleStatusChange(doc.doc_id, 'rechazado')}
                                                                className="flex items-center gap-1"
                                                            >
                                                                <XCircleIcon className="w-4 h-4" />
                                                                Rechazar
                                                            </Button>
                                                        </>
                                                    )}
                                                    {doc.curation_status === 'pendiente' && (
                                                        <Button
                                                            size="sm"
                                                            variant="secondary"
                                                            onClick={() => handleStatusChange(doc.doc_id, 'en_revision')}
                                                            className="flex items-center gap-1"
                                                        >
                                                            <ClockIcon className="w-4 h-4" />
                                                            Revisar
                                                        </Button>
                                                    )}
                                                </div>
                                            )}
                                        </div>
                                    </div>
                                </Card>
                            ))}
                        </div>
                    )}

                    {/* Document Detail Modal */}
                    <DocumentDetailModal
                        docId={selectedDocId}
                        isOpen={selectedDocId !== null}
                        onClose={() => setSelectedDocId(null)}
                    />
                </>
            )}

            {/* Tab Content: Galaxia */}
            {activeTab === 'galaxia' && (
                <div className="mt-0">
                    <GraphExplorer />
                </div>
            )}
        </div>
    );
};

export default Curation;
