import React, { useState, useRef, useEffect } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { API_URL } from '../services/api';
import type { ChatMessage, Reference } from '../types';
import Card from '../components/common/Card';
import Button from '../components/common/Button';
import ReferenceModal from '../components/common/ReferenceModal';
import { ProgressIndicator, type ProgressMessage } from '../components/chat/ProgressIndicator';
import { PaperAirplaneIcon, DocumentTextIcon } from '@heroicons/react/24/outline';

const Chat: React.FC = () => {
    const [messages, setMessages] = useState<ChatMessage[]>([]);
    const [input, setInput] = useState('');
    const [loading, setLoading] = useState(false);
    const [conversationId, setConversationId] = useState<string>('');
    const [selectedReference, setSelectedReference] = useState<Reference | null>(null);
    const [progressMessages, setProgressMessages] = useState<ProgressMessage[]>([]);
    const messagesEndRef = useRef<HTMLDivElement>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages, loading, progressMessages]);

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();
        if (!input.trim() || loading) return;

        const userMessage: ChatMessage = {
            id: Date.now().toString(),
            role: 'user',
            content: input,
            timestamp: new Date().toISOString(),
        };

        setMessages((prev) => [...prev, userMessage]);
        setInput('');
        setLoading(true);
        setProgressMessages([]);

        try {
            const response = await fetch(`${API_URL}/query/stream`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                },
                body: JSON.stringify({
                    question: userMessage.content,
                    conversation_id: conversationId || undefined,
                    enable_decomposition: true,
                    mode: 'hybrid'
                })
            });

            if (!response.ok) throw new Error('Network response was not ok');

            const reader = response.body?.getReader();
            const decoder = new TextDecoder();

            if (!reader) throw new Error('No reader available');

            while (true) {
                const { done, value } = await reader.read();
                if (done) break;

                const chunk = decoder.decode(value, { stream: true });
                const lines = chunk.split('\n');

                for (const line of lines) {
                    if (line.trim().startsWith('data: ')) {
                        try {
                            const jsonStr = line.trim().slice(6);
                            if (!jsonStr) continue;

                            const eventData = JSON.parse(jsonStr);

                            if (eventData.type === 'status') {
                                setProgressMessages(prev => [...prev, {
                                    type: 'status',
                                    message: eventData.data,
                                    timestamp: Date.now()
                                }]);
                            } else if (eventData.type === 'sub_query') {
                                setProgressMessages(prev => [...prev, {
                                    type: 'sub_query',
                                    message: eventData.data,
                                    timestamp: Date.now()
                                }]);
                            } else if (eventData.type === 'results') {
                                setProgressMessages(prev => [...prev, {
                                    type: 'results',
                                    message: eventData.data,
                                    timestamp: Date.now()
                                }]);
                            } else if (eventData.type === 'done') {
                                const data = eventData.data;
                                if (!conversationId) setConversationId(data.conversation_id);

                                const assistantMessage: ChatMessage = {
                                    id: (Date.now() + 1).toString(),
                                    role: 'assistant',
                                    content: data.answer,
                                    timestamp: new Date().toISOString(),
                                    references: data.references,
                                    usage: data.usage,
                                };
                                setMessages(prev => [...prev, assistantMessage]);
                                setLoading(false);
                            } else if (eventData.type === 'error') {
                                throw new Error(eventData.data);
                            }
                        } catch (e) {
                            console.error('Error parsing SSE event:', e);
                        }
                    }
                }
            }
        } catch (error) {
            console.error('Error sending query:', error);
            const errorMessage: ChatMessage = {
                id: (Date.now() + 1).toString(),
                role: 'assistant',
                content: 'Lo siento, ha ocurrido un error al procesar tu consulta. Por favor, intenta de nuevo.',
                timestamp: new Date().toISOString(),
            };
            setMessages((prev) => [...prev, errorMessage]);
            setLoading(false);
        }
    };

    const newConversation = () => {
        setMessages([]);
        setConversationId('');
        setProgressMessages([]);
    };

    return (
        <div className="space-y-4">
            <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between">
                    <h1 className="text-3xl font-bold text-ruta-verde-oscuro">
                        Consultas RAG
                    </h1>
                    <Button variant="secondary" onClick={newConversation}>
                        Nueva Conversación
                    </Button>
                </div>
                <p className="text-gray-600 max-w-3xl">
                    Realiza consultas en lenguaje natural sobre la base de conocimiento.
                    El sistema utilizará RAG (Retrieval Augmented Generation) para buscar información relevante y generar una respuesta fundamentada con referencias.
                </p>
            </div>

            {/* Chat Container */}
            <Card className="h-[600px] flex flex-col">
                {/* Messages */}
                <div className="flex-1 overflow-y-auto space-y-4 p-4">
                    {messages.length === 0 && !loading ? (
                        <div className="flex flex-col items-center justify-center h-full text-center">
                            <DocumentTextIcon className="w-16 h-16 text-gray-300 mb-4" />
                            <h3 className="text-xl font-semibold text-gray-600 mb-2">
                                ¿En qué puedo ayudarte?
                            </h3>
                            <p className="text-gray-500 max-w-md">
                                Realiza consultas sobre los documentos del sistema.
                                Utilizamos inteligencia artificial para brindarte respuestas precisas con referencias.
                            </p>
                        </div>
                    ) : (
                        <>
                            {messages.map((message) => (
                                <div
                                    key={message.id}
                                    className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
                                >
                                    <div
                                        className={`
                      max-w-[80%] rounded-lg p-4
                      ${message.role === 'user'
                                                ? 'bg-ruta-verde text-ruta-verde-oscuro'
                                                : 'bg-white border border-gray-200'
                                            }
                    `}
                                    >
                                        {/* Markdown Content - Styled for readability */}
                                        <div className={`prose ${message.role === 'user' ? 'prose-invert' : 'prose-slate'} max-w-none`}>
                                            <ReactMarkdown remarkPlugins={[remarkGfm]}>
                                                {message.content}
                                            </ReactMarkdown>
                                        </div>

                                        {/* References - Clickable */}
                                        {message.references && message.references.length > 0 && (
                                            <div className="mt-3 pt-3 border-t border-gray-200">
                                                <p className="text-xs font-semibold text-gray-600 mb-2">Referencias:</p>
                                                <div className="space-y-1">
                                                    {message.references.map((ref, idx) => (
                                                        <div
                                                            key={idx}
                                                            className="text-xs text-gray-600 cursor-pointer hover:text-ruta-verde-oscuro hover:bg-gray-50 p-1 rounded transition-colors"
                                                            onClick={() => setSelectedReference(ref)}
                                                        >
                                                            <span className="font-medium">[{idx + 1}]</span> {ref.citation}
                                                        </div>
                                                    ))}
                                                </div>
                                            </div>
                                        )}

                                        {/* Usage Stats */}
                                        {message.usage && message.usage.cost_total_usd !== undefined && (
                                            <div className="mt-2 text-xs text-gray-500">
                                                Tokens: {(message.usage.tokens_input || 0) + (message.usage.tokens_output || 0)} |
                                                Costo: ${message.usage.cost_total_usd.toFixed(6)}
                                            </div>
                                        )}
                                    </div>
                                </div>
                            ))}

                            {/* Loading Indicator - Typing animation OR Progress */}
                            {loading && (
                                <div className="flex justify-start w-full">
                                    <div className="max-w-[80%] w-full">
                                        {progressMessages.length > 0 ? (
                                            <ProgressIndicator messages={progressMessages} />
                                        ) : (
                                            <div className="rounded-lg p-4 bg-white border border-gray-200">
                                                <div className="flex items-center gap-2">
                                                    <div className="flex gap-1">
                                                        <div className="w-2 h-2 bg-ruta-verde rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></div>
                                                        <div className="w-2 h-2 bg-ruta-verde rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></div>
                                                        <div className="w-2 h-2 bg-ruta-verde rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></div>
                                                    </div>
                                                    <span className="text-sm text-gray-500">Iniciando...</span>
                                                </div>
                                            </div>
                                        )}
                                    </div>
                                </div>
                            )}

                            <div ref={messagesEndRef} />
                        </>
                    )}
                </div>

                {/* Input Form */}
                <form onSubmit={handleSubmit} className="border-t border-gray-200 p-4">
                    <div className="flex gap-2">
                        <input
                            type="text"
                            value={input}
                            onChange={(e) => setInput(e.target.value)}
                            placeholder="Escribe tu consulta aquí..."
                            className="flex-1 px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                            disabled={loading}
                        />
                        <Button
                            type="submit"
                            variant="primary"
                            disabled={!input.trim() || loading}
                            className="flex items-center gap-2"
                        >
                            <PaperAirplaneIcon className="w-5 h-5" />
                            {loading ? 'Procesando...' : 'Enviar'}
                        </Button>
                    </div>
                    {loading && (
                        <div className="mt-2 text-xs text-gray-500">
                            💡 <span className="italic">Esta consulta puede tomar algunos segundos mientras procesamos la información...</span>
                        </div>
                    )}
                </form>
            </Card>

            {/* Reference Modal */}
            <ReferenceModal
                reference={selectedReference}
                isOpen={!!selectedReference}
                onClose={() => setSelectedReference(null)}
            />
        </div>
    );
};

export default Chat;
