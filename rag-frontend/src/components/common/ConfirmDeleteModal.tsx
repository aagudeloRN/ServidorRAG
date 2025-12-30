import React, { useState } from 'react';
import { XMarkIcon } from '@heroicons/react/24/outline';

interface ConfirmDeleteModalProps {
    isOpen: boolean;
    docTitle: string;
    docAuthor?: string;
    docYear?: number;
    onConfirm: () => void;
    onCancel: () => void;
}

const ConfirmDeleteModal: React.FC<ConfirmDeleteModalProps> = ({
    isOpen,
    docTitle,
    docAuthor,
    docYear,
    onConfirm,
    onCancel
}) => {
    const [confirmText, setConfirmText] = useState('');
    const isConfirmValid = confirmText === 'ELIMINAR';

    if (!isOpen) return null;

    return (
        <div className="fixed inset-0 z-[60] overflow-y-auto" onClick={onCancel}>
            <div className="flex items-center justify-center min-h-screen px-4 pt-4 pb-20">
                <div className="fixed inset-0 bg-gray-500 bg-opacity-75 transition-opacity"></div>

                <div
                    className="inline-block w-full max-w-md my-8 overflow-hidden text-left align-middle transition-all transform bg-white shadow-xl rounded-2xl"
                    onClick={(e) => e.stopPropagation()}
                >
                    <div className="p-6">
                        <div className="flex items-start justify-between mb-4">
                            <div className="flex items-center gap-3">
                                <div className="flex-shrink-0 flex items-center justify-center w-12 h-12 mx-auto bg-red-100 rounded-full">
                                    <svg className="w-6 h-6 text-red-600" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                                    </svg>
                                </div>
                                <h3 className="text-lg font-medium leading-6 text-gray-900">
                                    ¿Eliminar este documento?
                                </h3>
                            </div>
                            <button
                                onClick={onCancel}
                                className="p-1 text-gray-400 hover:text-gray-600 transition-colors"
                            >
                                <XMarkIcon className="w-5 h-5" />
                            </button>
                        </div>

                        <div className="mt-4">
                            <div className="p-3 bg-gray-50 rounded-lg mb-4">
                                <p className="font-semibold text-gray-900">{docTitle}</p>
                                {(docAuthor || docYear) && (
                                    <p className="text-sm text-gray-600 mt-1">
                                        {docAuthor}{docYear ? `, ${docYear}` : ''}
                                    </p>
                                )}
                            </div>

                            <div className="bg-red-50 border border-red-200 rounded-lg p-4 mb-4">
                                <p className="text-sm text-red-800 font-medium mb-2">
                                    ⚠️ Esta acción NO se puede deshacer fácilmente
                                </p>
                                <ul className="text-sm text-red-700 list-disc list-inside space-y-1">
                                    <li>No aparecerá en búsquedas</li>
                                    <li>No estará disponible en consultas RAG</li>
                                    <li>Se mantendrá un registro de auditoría</li>
                                </ul>
                            </div>

                            <div className="mb-4">
                                <label className="block text-sm font-medium text-gray-700 mb-2">
                                    Para confirmar, escribe: <span className="font-bold">ELIMINAR</span>
                                </label>
                                <input
                                    type="text"
                                    value={confirmText}
                                    onChange={(e) => setConfirmText(e.target.value)}
                                    placeholder="Escribe ELIMINAR"
                                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-red-500"
                                    autoFocus
                                />
                            </div>
                        </div>

                        <div className="mt-6 flex gap-3 justify-end">
                            <button
                                onClick={onCancel}
                                className="px-4 py-2 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded-md hover:bg-gray-50"
                            >
                                Cancelar
                            </button>
                            <button
                                onClick={onConfirm}
                                disabled={!isConfirmValid}
                                className={`px-4 py-2 text-sm font-medium text-white rounded-md ${isConfirmValid
                                        ? 'bg-red-600 hover:bg-red-700'
                                        : 'bg-gray-300 cursor-not-allowed'
                                    }`}
                            >
                                🗑️ Eliminar Definitivamente
                            </button>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default ConfirmDeleteModal;
