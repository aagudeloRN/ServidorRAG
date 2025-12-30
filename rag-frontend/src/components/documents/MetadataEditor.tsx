import React, { useState } from 'react';
import { XMarkIcon, PlusIcon } from '@heroicons/react/24/outline';
import type { Document } from '../../types';
import ConfirmDeleteModal from '../common/ConfirmDeleteModal';

interface MetadataEditorProps {
    document: Document;
    onSave: (updates: Partial<Document>, reason: string) => Promise<void>;
    onCancel: () => void;
    onDelete?: (docId: string, reason: string) => Promise<void>;
    isNewDocument?: boolean;
}

const MetadataEditor: React.FC<MetadataEditorProps> = ({
    document,
    onSave,
    onCancel,
    onDelete,
    isNewDocument = false
}) => {
    const [formData, setFormData] = useState({
        title: document.title || '',
        corporate_author: document.corporate_author || '',
        publication_year: document.publication_year || null,
        original_url: document.original_url || '',
        summary_abstract: document.summary_abstract || '',
        keywords_ocde: document.keywords_ocde || [],
        curator_notes: document.curator_notes || ''
    });

    const [editReason, setEditReason] = useState(isNewDocument ? 'Initial ingestion' : '');
    const [newKeyword, setNewKeyword] = useState('');
    const [showDeleteConfirm, setShowDeleteConfirm] = useState(false);
    const [isSaving, setIsSaving] = useState(false);

    const handleInputChange = (field: string, value: any) => {
        setFormData(prev => ({ ...prev, [field]: value }));
    };

    const addKeyword = () => {
        if (newKeyword.trim()) {
            setFormData(prev => ({
                ...prev,
                keywords_ocde: [...prev.keywords_ocde, newKeyword.trim()]
            }));
            setNewKeyword('');
        }
    };

    const removeKeyword = (index: number) => {
        setFormData(prev => ({
            ...prev,
            keywords_ocde: prev.keywords_ocde.filter((_, i) => i !== index)
        }));
    };

    const handleSave = async () => {
        if (!editReason.trim()) {
            alert('Por favor ingresa una razón para la edición');
            return;
        }

        if (!formData.title.trim()) {
            alert('El título no puede estar vacío');
            return;
        }

        setIsSaving(true);
        try {
            await onSave(formData, editReason);
        } catch (error) {
            console.error('Error saving metadata:', error);
            alert('Error al guardar los cambios');
        } finally {
            setIsSaving(false);
        }
    };

    const handleDelete = async () => {
        const reason = prompt('Ingresa la razón de eliminación:');
        if (!reason || !reason.trim()) {
            return;
        }

        if (onDelete) {
            try {
                await onDelete(document.doc_id, reason);
                setShowDeleteConfirm(false);
            } catch (error) {
                console.error('Error deleting document:', error);
                alert('Error al eliminar el documento');
            }
        }
    };

    return (
        <>
            <div className="p-6">
                {/* Header */}
                <div className="flex items-start justify-between mb-6 pb-4 border-b border-gray-200">
                    <h2 className="text-2xl font-bold text-ruta-verde-oscuro">
                        {isNewDocument ? 'Curar Nuevo Documento' : 'Editar Metadatos'}
                    </h2>
                    <button
                        onClick={onCancel}
                        className="p-2 text-gray-400 hover:text-gray-600 transition-colors"
                    >
                        <XMarkIcon className="w-6 h-6" />
                    </button>
                </div>

                {/* Form */}
                <div className="space-y-4 max-h-[60vh] overflow-y-auto pr-2">
                    {/* Title */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Título *
                        </label>
                        <input
                            type="text"
                            value={formData.title}
                            onChange={(e) => handleInputChange('title', e.target.value)}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                            placeholder="Título del documento"
                        />
                    </div>

                    {/* Corporate Author */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Autor Corporativo
                        </label>
                        <input
                            type="text"
                            value={formData.corporate_author}
                            onChange={(e) => handleInputChange('corporate_author', e.target.value)}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                            placeholder="Organización o entidad"
                        />
                    </div>

                    {/* Year */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Año de Publicación
                        </label>
                        <input
                            type="number"
                            value={formData.publication_year || ''}
                            onChange={(e) => handleInputChange('publication_year', e.target.value ? parseInt(e.target.value) : null)}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                            placeholder="2024"
                        />
                    </div>

                    {/* URL */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            URL Original
                        </label>
                        <input
                            type="url"
                            value={formData.original_url}
                            onChange={(e) => handleInputChange('original_url', e.target.value)}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                            placeholder="https://..."
                        />
                    </div>

                    {/* Abstract */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Resumen
                        </label>
                        <textarea
                            value={formData.summary_abstract}
                            onChange={(e) => handleInputChange('summary_abstract', e.target.value)}
                            rows={4}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                            placeholder="Resumen del documento..."
                        />
                    </div>

                    {/* Keywords */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Keywords OCDE
                        </label>
                        <div className="flex gap-2 mb-2">
                            <input
                                type="text"
                                value={newKeyword}
                                onChange={(e) => setNewKeyword(e.target.value)}
                                onKeyPress={(e) => e.key === 'Enter' && (e.preventDefault(), addKeyword())}
                                className="flex-1 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                                placeholder="Agregar keyword..."
                            />
                            <button
                                onClick={addKeyword}
                                className="px-3 py-2 bg-ruta-verde text-ruta-verde-oscuro rounded-md hover:bg-ruta-verde-claro transition-colors"
                            >
                                <PlusIcon className="w-5 h-5" />
                            </button>
                        </div>
                        <div className="flex flex-wrap gap-2">
                            {formData.keywords_ocde.map((keyword, idx) => (
                                <span
                                    key={idx}
                                    className="inline-flex items-center gap-1 px-3 py-1 bg-ruta-verde-claro text-ruta-verde-oscuro rounded-full text-sm"
                                >
                                    {keyword}
                                    <button
                                        onClick={() => removeKeyword(idx)}
                                        className="hover:text-red-600 transition-colors"
                                    >
                                        <XMarkIcon className="w-4 h-4" />
                                    </button>
                                </span>
                            ))}
                        </div>
                    </div>

                    {/* Curator Notes */}
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Notas del Curador
                        </label>
                        <textarea
                            value={formData.curator_notes}
                            onChange={(e) => handleInputChange('curator_notes', e.target.value)}
                            rows={3}
                            className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                            placeholder="Notas adicionales..."
                        />
                    </div>

                    {/* Edit Reason */}
                    {!isNewDocument && (
                        <div className="pt-4 border-t border-gray-200">
                            <label className="block text-sm font-medium text-gray-700 mb-1">
                                Razón de Edición *
                            </label>
                            <input
                                type="text"
                                value={editReason}
                                onChange={(e) => setEditReason(e.target.value)}
                                className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                                placeholder="Ej: Corrección de keywords, actualización de autor..."
                            />
                        </div>
                    )}
                </div>

                {/* Actions */}
                <div className="mt-6 flex justify-between items-center pt-4 border-t border-gray-200">
                    <button
                        onClick={onCancel}
                        className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
                    >
                        Cancelar
                    </button>
                    <button
                        onClick={handleSave}
                        disabled={isSaving || !editReason.trim()}
                        className={`px-4 py-2 text-sm font-medium text-white rounded-md ${isSaving || !editReason.trim()
                            ? 'bg-gray-400 cursor-not-allowed'
                            : 'bg-ruta-verde-oscuro hover:bg-ruta-azul'
                            }`}
                    >
                        {isSaving ? 'Guardando...' : (isNewDocument ? 'Guardar e Ingestar' : 'Guardar Cambios')}
                    </button>
                </div>

                {/* Danger Zone */}
                {onDelete && !isNewDocument && (
                    <div className="mt-6 pt-6 border-t-2 border-red-200">
                        <h3 className="text-sm font-semibold text-red-600 mb-2">⚠️ Zona Peligrosa</h3>
                        <p className="text-sm text-gray-600 mb-3">
                            Eliminar este documento lo marcará como inactivo. Esta acción es reversible solo por un administrador.
                        </p>
                        <button
                            onClick={() => setShowDeleteConfirm(true)}
                            className="px-4 py-2 text-sm font-medium text-white bg-red-600 rounded-md hover:bg-red-700"
                        >
                            🗑️ Eliminar Documento
                        </button>
                    </div>
                )}
            </div>

            {/* Delete Confirmation Modal */}
            <ConfirmDeleteModal
                isOpen={showDeleteConfirm}
                docTitle={document.title}
                docAuthor={document.corporate_author || undefined}
                docYear={document.publication_year || undefined}
                onConfirm={handleDelete}
                onCancel={() => setShowDeleteConfirm(false)}
            />
        </>
    );
};

export default MetadataEditor;
