import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { CloudArrowUpIcon, DocumentTextIcon, CheckCircleIcon, ExclamationCircleIcon } from '@heroicons/react/24/outline';
import { documentsAPI } from '../services/api';
import MetadataEditor from '../components/documents/MetadataEditor';
import type { Document } from '../types';

// Steps: 'upload' | 'review' | 'success' | 'error'
type UploadStep = 'upload' | 'review' | 'success' | 'error';

const UploadWizard: React.FC = () => {
    const [step, setStep] = useState<UploadStep>('upload');
    const [file, setFile] = useState<File | null>(null);
    const [tempFileId, setTempFileId] = useState<string | null>(null);
    const [metadata, setMetadata] = useState<Partial<Document> | null>(null);
    const [loading, setLoading] = useState(false);
    const [errorMsg, setErrorMsg] = useState('');

    // --- Step 1: Upload & Analyze ---
    const onDrop = useCallback(async (acceptedFiles: File[]) => {
        const uploadedFile = acceptedFiles[0];
        if (!uploadedFile) return;

        if (uploadedFile.type !== 'application/pdf') {
            setErrorMsg('Solo se permiten archivos PDF.');
            return;
        }

        setFile(uploadedFile);
        setLoading(true);
        setErrorMsg('');

        try {
            const response = await documentsAPI.analyzeDocument(uploadedFile);
            setTempFileId(response.data.temp_file_id);
            setMetadata(response.data.metadata);
            setStep('review');
        } catch (error) {
            console.error('Error analyzing document:', error);
            setErrorMsg('Error al analizar el documento. Inténtalo de nuevo.');
            setStep('error');
        } finally {
            setLoading(false);
        }
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: { 'application/pdf': ['.pdf'] },
        maxFiles: 1
    });

    // --- Step 2: Review & Ingest ---
    const handleIngest = async (curatedMetadata: Partial<Document>) => {
        if (!tempFileId) return;

        setLoading(true);
        try {
            await documentsAPI.ingestDocument(tempFileId, curatedMetadata);
            setStep('success');
        } catch (error) {
            console.error('Error ingesting document:', error);
            setErrorMsg('Error al guardar el documento.');
            setStep('error');
        } finally {
            setLoading(false);
        }
    };

    // --- Render Helpers ---
    const renderUploadStep = () => (
        <div className="max-w-2xl mx-auto mt-10">
            <h2 className="text-2xl font-bold text-gray-800 mb-2 text-center">Subir Nuevo Documento</h2>
            <p className="text-gray-600 mb-8 text-center">
                Sube archivos PDF para enriquecer la base de conocimiento.
                El sistema analizará automáticamente el contenido para extraer metadatos antes de la ingestión final.
            </p>

            <div
                {...getRootProps()}
                className={`border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-colors
                    ${isDragActive ? 'border-ruta-verde bg-ruta-verde-claro/20' : 'border-gray-300 hover:border-ruta-verde hover:bg-gray-50'}
                `}
            >
                <input {...getInputProps()} />
                <CloudArrowUpIcon className="w-16 h-16 text-gray-400 mx-auto mb-4" />
                {isDragActive ? (
                    <p className="text-lg text-ruta-verde font-medium">¡Suelta el archivo aquí!</p>
                ) : (
                    <div>
                        <p className="text-lg text-gray-600 font-medium">Arrastra un PDF aquí, o haz clic para seleccionar</p>
                        <p className="text-sm text-gray-400 mt-2">Solo archivos PDF hasta 50MB</p>
                    </div>
                )}
            </div>

            {loading && (
                <div className="mt-8 text-center">
                    <div className="animate-spin rounded-full h-10 w-10 border-b-2 border-ruta-verde mx-auto"></div>
                    <p className="mt-3 text-gray-600 font-medium">Analizando documento con IA...</p>
                    <p className="text-xs text-gray-400">Extrayendo título, autor y resumen</p>
                </div>
            )}

            {errorMsg && (
                <div className="mt-6 p-4 bg-red-50 text-red-700 rounded-lg flex items-center gap-2">
                    <ExclamationCircleIcon className="w-5 h-5" />
                    {errorMsg}
                </div>
            )}
        </div>
    );

    const renderReviewStep = () => (
        <div className="max-w-4xl mx-auto mt-6">
            <div className="mb-6 flex items-center justify-between">
                <h2 className="text-2xl font-bold text-gray-800">Revisar y Curar Metadatos</h2>
                <span className="px-3 py-1 bg-blue-100 text-blue-800 rounded-full text-sm font-medium">
                    Extracción IA Completada
                </span>
            </div>

            <div className="bg-white rounded-xl shadow-lg border border-gray-200 overflow-hidden">
                <div className="p-6 bg-gray-50 border-b border-gray-200 flex items-center gap-3">
                    <DocumentTextIcon className="w-8 h-8 text-gray-500" />
                    <div>
                        <p className="text-sm text-gray-500 font-medium">Archivo original</p>
                        <p className="text-gray-900 font-semibold">{file?.name}</p>
                    </div>
                </div>

                {/* Reusing MetadataEditor but adapting it for creation context */}
                {/* We pass a dummy "onDelete" because it's required but not used here */}
                <MetadataEditor
                    document={metadata as Document}
                    onSave={handleIngest}
                    onCancel={() => setStep('upload')}
                    onDelete={async () => setStep('upload')}
                    isNewDocument={true} // New prop we might need to add to MetadataEditor to hide "Delete" and change button text
                />
            </div>
        </div>
    );

    const renderSuccessStep = () => (
        <div className="max-w-lg mx-auto mt-20 text-center">
            <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
                <CheckCircleIcon className="w-12 h-12 text-green-600" />
            </div>
            <h2 className="text-3xl font-bold text-gray-800 mb-4">¡Documento Guardado!</h2>
            <p className="text-gray-600 mb-8">
                El documento ha sido enviado a la cola de ingestión con tus metadatos curados.
                Estará disponible en el sistema en breve.
            </p>
            <div className="flex justify-center gap-4">
                <button
                    onClick={() => {
                        setStep('upload');
                        setFile(null);
                        setMetadata(null);
                    }}
                    className="px-6 py-2 bg-ruta-verde text-white rounded-lg hover:bg-ruta-verde-oscuro transition-colors font-medium"
                >
                    Subir Otro
                </button>
                <a
                    href="/curation"
                    className="px-6 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors font-medium"
                >
                    Ir a Curaduría
                </a>
            </div>
        </div>
    );

    return (
        <div className="min-h-screen bg-gray-50 py-8 px-4">
            {step === 'upload' && renderUploadStep()}
            {step === 'review' && renderReviewStep()}
            {step === 'success' && renderSuccessStep()}
            {step === 'error' && (
                <div className="text-center mt-20">
                    <h2 className="text-2xl font-bold text-red-600 mb-4">Ocurrió un error</h2>
                    <p className="text-gray-600 mb-6">{errorMsg}</p>
                    <button
                        onClick={() => setStep('upload')}
                        className="px-6 py-2 bg-gray-800 text-white rounded-lg hover:bg-gray-900"
                    >
                        Intentar de nuevo
                    </button>
                </div>
            )}
        </div>
    );
};

export default UploadWizard;
