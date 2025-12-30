import React from 'react';
import { XMarkIcon } from '@heroicons/react/24/outline';
import type { Reference } from '../../types';

interface ReferenceModalProps {
    reference: Reference | null;
    isOpen: boolean;
    onClose: () => void;
}

const ReferenceModal: React.FC<ReferenceModalProps> = ({ reference, isOpen, onClose }) => {
    if (!isOpen || !reference) return null;

    return (
        <div className="fixed inset-0 z-50 overflow-y-auto" onClick={onClose}>
            <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20 text-center sm:p-0">
                {/* Backdrop */}
                <div className="fixed inset-0 transition-opacity bg-gray-500 bg-opacity-75" aria-hidden="true"></div>

                {/* Modal */}
                <div
                    className="inline-block w-full max-w-2xl p-6 my-8 overflow-hidden text-left align-middle transition-all transform bg-white shadow-xl rounded-2xl"
                    onClick={(e) => e.stopPropagation()}
                >
                    {/* Header */}
                    <div className="flex items-start justify-between mb-4">
                        <h3 className="text-2xl font-bold text-ruta-verde-oscuro">
                            Referencia Completa
                        </h3>
                        <button
                            onClick={onClose}
                            className="p-1 text-gray-400 hover:text-gray-600 transition-colors"
                        >
                            <XMarkIcon className="w-6 h-6" />
                        </button>
                    </div>

                    {/* Content */}
                    <div className="space-y-4">
                        {/* Citation */}
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-1">
                                Citación APA
                            </label>
                            <p className="text-gray-900 bg-gray-50 p-3 rounded-lg border border-gray-200">
                                {reference.citation}
                            </p>
                        </div>

                        {/* Title */}
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-1">
                                Título
                            </label>
                            <p className="text-gray-900">{reference.title}</p>
                        </div>

                        {/* Abstract/Summary */}
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-1">
                                Resumen
                            </label>
                            <p className="text-sm text-gray-700 bg-gray-50 p-3 rounded-lg border border-gray-200 max-h-32 overflow-y-auto">
                                {reference.abstract || 'Sin información'}
                            </p>
                        </div>

                        {/* Original URL */}
                        <div>
                            <label className="block text-sm font-semibold text-gray-700 mb-1">
                                Página Web Original
                            </label>
                            {reference.url ? (
                                <a
                                    href={reference.url}
                                    target="_blank"
                                    rel="noopener noreferrer"
                                    className="text-sm text-ruta-verde-oscuro hover:text-ruta-verde underline"
                                >
                                    {reference.url}
                                </a>
                            ) : (
                                <p className="text-sm text-gray-500">Sin información</p>
                            )}
                        </div>

                        {/* Relevance Score */}
                        {reference.relevance_score !== undefined && (
                            <div>
                                <label className="block text-sm font-semibold text-gray-700 mb-1">
                                    Score de Relevancia
                                </label>
                                <div className="flex items-center gap-2">
                                    <div className="flex-1 bg-gray-200 rounded-full h-2">
                                        <div
                                            className="bg-ruta-verde h-2 rounded-full transition-all"
                                            style={{ width: `${reference.relevance_score * 100}%` }}
                                        ></div>
                                    </div>
                                    <span className="text-sm text-gray-600">
                                        {(reference.relevance_score * 100).toFixed(0)}%
                                    </span>
                                </div>
                            </div>
                        )}

                        {/* Actions */}
                        <div className="flex gap-2 mt-6 pt-4 border-t border-gray-200">
                            <button
                                onClick={() => window.open(`/curation?doc=${reference.doc_id}`, '_blank')}
                                className="flex-1 btn-secondary"
                            >
                                Ver en Curaduría
                            </button>
                            <button
                                onClick={onClose}
                                className="flex-1 btn-primary"
                            >
                                Cerrar
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default ReferenceModal;
