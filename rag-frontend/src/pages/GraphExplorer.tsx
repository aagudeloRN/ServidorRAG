import React, { useState, useEffect, useRef } from 'react';
import CytoscapeComponent from 'react-cytoscapejs';
import type Cytoscape from 'cytoscape';
import { MagnifyingGlassIcon, XMarkIcon } from '@heroicons/react/24/outline';
import api from '../services/api';

interface GraphNode {
    id: string;
    name: string;
    type: 'entity' | 'document';
    degree?: number;
    labels?: string[];
}

interface GraphEdge {
    source: string;
    target: string;
    relationship: string;
}

interface EntityDocument {
    doc_id: string;
    title: string;
    file_path: string;
    relationship: string;
    created_at?: string;
}

interface RelatedEntity {
    name: string;
    frequency: number;
    shared_docs: number;
}

interface RelatedInfo {
    related_entities: RelatedEntity[];
    tags: string[];
}

const GraphExplorer: React.FC = () => {
    const [elements, setElements] = useState<any[]>([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState<string | null>(null);
    const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
    const [searchTerm, setSearchTerm] = useState('');
    const [stats, setStats] = useState({ nodes: 0, edges: 0 });
    const cyRef = useRef<Cytoscape.Core | null>(null);
    const [documents, setDocuments] = useState<EntityDocument[]>([]);
    const [loadingDocs, setLoadingDocs] = useState(false);
    const [relatedInfo, setRelatedInfo] = useState<RelatedInfo>({ related_entities: [], tags: [] });
    const [loadingRelated, setLoadingRelated] = useState(false);

    // Ruta N Brand Colors
    const BRAND_COLORS = {
        verdeOscuro: '#253d36',
        verde: '#c0d400',
        aguaMarina: '#00b8a3',
        azul: '#0068ff',
        amarillo: '#ffca00',
        naranja: '#ff4c17'
    };

    useEffect(() => {
        fetchGraphData();
    }, []);

    const fetchGraphData = async () => {
        try {
            setLoading(true);
            const response = await api.get('/graph/overview', {
                params: { limit: 100 }
            });

            // Transform to Cytoscape format
            const nodes = response.data.nodes.map((node: GraphNode) => ({
                data: {
                    id: node.id,
                    label: node.name,
                    nodeType: node.type,
                    degree: node.degree || 0,
                    labels: node.labels || []
                }
            }));

            const edges = response.data.edges.map((edge: GraphEdge, idx: number) => ({
                data: {
                    id: `edge-${idx}`,
                    source: edge.source,
                    target: edge.target,
                    label: edge.relationship
                }
            }));

            setElements([...nodes, ...edges]);
            setStats({ nodes: nodes.length, edges: edges.length });
            setError(null);
        } catch (err: any) {
            console.error('Error fetching graph:', err);
            setError(err.response?.data?.detail || 'Error al cargar el grafo de conocimiento');
        } finally {
            setLoading(false);
        }
    };

    const handleSearch = (term: string) => {
        setSearchTerm(term);

        if (!cyRef.current) return;

        if (!term) {
            // Reset all nodes
            cyRef.current.nodes().removeClass('highlighted dimmed');
            cyRef.current.edges().removeClass('highlighted');
            return;
        }

        const cy = cyRef.current;

        // Find matching nodes
        const matchingNodes = cy.nodes().filter((node: any) => {
            const label = node.data('label') || '';
            return label.toLowerCase().includes(term.toLowerCase());
        });

        // Dim all nodes first
        cy.nodes().addClass('dimmed');
        cy.edges().removeClass('highlighted');

        // Highlight matching nodes and their connections
        matchingNodes.removeClass('dimmed').addClass('highlighted');
        matchingNodes.connectedEdges().addClass('highlighted');
        matchingNodes.neighborhood().removeClass('dimmed');
    };

    const fetchEntityDocuments = async (entityId: string) => {
        try {
            setLoadingDocs(true);
            const response = await api.get(`/graph/entity/${encodeURIComponent(entityId)}/documents`);
            setDocuments(response.data.documents || []);
        } catch (err: any) {
            if (err.response?.status !== 404) {
                console.error('Error fetching entity documents:', err);
            }
            setDocuments([]);
        } finally {
            setLoadingDocs(false);
        }
    };

    const fetchRelatedInfo = async (entityId: string) => {
        try {
            setLoadingRelated(true);
            const response = await api.get(`/graph/entity/${encodeURIComponent(entityId)}/related`);
            setRelatedInfo(response.data);
        } catch (err: any) {
            if (err.response?.status !== 404) {
                console.error('Error fetching related info:', err);
            }
            setRelatedInfo({ related_entities: [], tags: [] });
        } finally {
            setLoadingRelated(false);
        }
    };

    const cytoscapeStylesheet: any[] = [
        {
            selector: 'node',
            style: {
                'background-color': (ele: any) =>
                    ele.data('nodeType') === 'document' ? BRAND_COLORS.azul : BRAND_COLORS.aguaMarina,
                'label': 'data(label)',
                'color': '#ffffff',
                'text-outline-color': '#000000',
                'text-outline-width': 2,
                'font-size': '10px',
                'width': (ele: any) => Math.max(20, 20 + (ele.data('degree') || 0) * 2),
                'height': (ele: any) => Math.max(20, 20 + (ele.data('degree') || 0) * 2),
                'text-valign': 'center',
                'text-halign': 'center',
                'overlay-opacity': 0
            }
        },
        {
            selector: 'node.highlighted',
            style: {
                'background-color': BRAND_COLORS.verde,
                'border-width': 3,
                'border-color': BRAND_COLORS.amarillo,
                'font-size': '14px',
                'z-index': 999
            }
        },
        {
            selector: 'node.dimmed',
            style: {
                'opacity': 0.3
            }
        },
        {
            selector: 'node:selected',
            style: {
                'background-color': BRAND_COLORS.naranja,
                'border-width': 3,
                'border-color': BRAND_COLORS.amarillo
            }
        },
        {
            selector: 'edge',
            style: {
                'width': 1,
                'line-color': 'rgba(255, 255, 255, 0.3)',
                'target-arrow-color': 'rgba(255, 255, 255, 0.3)',
                'target-arrow-shape': 'triangle',
                'curve-style': 'bezier',
                'arrow-scale': 0.8
            }
        },
        {
            selector: 'edge.highlighted',
            style: {
                'width': 2,
                'line-color': BRAND_COLORS.verde,
                'target-arrow-color': BRAND_COLORS.verde,
                'z-index': 999
            }
        }
    ];

    const layout = {
        name: 'cose',
        animate: true,
        animationDuration: 500,
        padding: 50,
        nodeRepulsion: 8000,
        idealEdgeLength: 100,
        edgeElasticity: 100,
        nestingFactor: 1.2,
        gravity: 1,
        numIter: 1000,
        randomize: true
    };

    if (loading) {
        return (
            <div className="flex justify-center items-center h-screen">
                <div className="animate-spin rounded-full h-16 w-16 border-t-4 border-b-4" style={{ borderColor: BRAND_COLORS.verde }}></div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="p-8">
                <div className="bg-red-100 border border-red-400 text-red-700 px-4 py-3 rounded">
                    {error}
                </div>
            </div>
        );
    }

    return (
        <div className="h-screen p-4" style={{ backgroundColor: BRAND_COLORS.verdeOscuro }}>
            {/* Header */}
            <div className="bg-white rounded-lg shadow-lg p-4 mb-4">
                <div className="flex items-center gap-4">
                    <h1 className="text-3xl font-bold flex-grow" style={{ color: BRAND_COLORS.verdeOscuro }}>
                        Galaxia de Conocimiento
                    </h1>

                    <div className="relative">
                        <input
                            type="text"
                            placeholder="Buscar entidades..."
                            value={searchTerm}
                            onChange={(e) => handleSearch(e.target.value)}
                            className="pl-10 pr-4 py-2 border rounded-lg w-80 focus:outline-none focus:ring-2 focus:ring-blue-500"
                        />
                        <MagnifyingGlassIcon className="absolute left-3 top-3 w-5 h-5" style={{ color: BRAND_COLORS.azul }} />
                    </div>

                    <div className="flex gap-2">
                        <span className="px-4 py-2 rounded-lg font-semibold text-sm" style={{ backgroundColor: BRAND_COLORS.amarillo }}>
                            {stats.nodes} nodos
                        </span>
                        <span className="px-4 py-2 rounded-lg font-semibold text-sm" style={{ backgroundColor: BRAND_COLORS.verde }}>
                            {stats.edges} conexiones
                        </span>
                    </div>
                </div>
            </div>

            {/* Graph Visualization */}
            <div className="relative bg-gray-900 rounded-lg shadow-lg overflow-hidden" style={{ height: 'calc(100vh - 140px)' }}>
                <CytoscapeComponent
                    elements={elements}
                    style={{ width: '100%', height: '100%' }}
                    stylesheet={cytoscapeStylesheet}
                    layout={layout}
                    cy={(cy: any) => {
                        cyRef.current = cy;

                        // Node click event
                        cy.on('tap', 'node', (evt: any) => {
                            const node = evt.target;
                            const data = node.data();

                            setSelectedNode({
                                id: data.id,
                                name: data.label,
                                type: data.nodeType,
                                degree: data.degree,
                                labels: data.labels
                            });

                            // Load documents if entity node
                            if (data.nodeType === 'entity') {
                                fetchEntityDocuments(data.id);
                                fetchRelatedInfo(data.id);
                            }

                            // Highlight connected nodes
                            cy.nodes().removeClass('highlighted dimmed');
                            cy.edges().removeClass('highlighted');

                            node.addClass('highlighted');
                            node.connectedEdges().addClass('highlighted');
                            node.neighborhood().addClass('highlighted');

                            // Dim non-connected nodes
                            cy.nodes().not(node.closedNeighborhood()).addClass('dimmed');
                        });

                        // Background click - reset
                        cy.on('tap', (evt: any) => {
                            if (evt.target === cy) {
                                setSelectedNode(null);
                                cy.nodes().removeClass('highlighted dimmed');
                                cy.edges().removeClass('highlighted');
                            }
                        });
                    }}
                />

                {/* Node Info Panel */}
                {selectedNode && (
                    <div className="absolute top-4 right-4 w-80 bg-white rounded-lg shadow-xl p-4 max-h-96 overflow-y-auto">
                        <div className="flex justify-between items-center mb-4">
                            <div className="flex items-center justify-between mb-4">
                                <h3 className="text-lg font-bold" style={{ color: BRAND_COLORS.verdeOscuro }}>
                                    Detalles
                                </h3>
                                {selectedNode.type === 'entity' && (
                                    <button
                                        onClick={async () => {
                                            if (!selectedNode.id) return;
                                            try {
                                                await api.post(`/graph/entity/${encodeURIComponent(selectedNode.id)}/hide`, null, {
                                                    params: { reason: 'manual' }
                                                });
                                                // Reload graph data
                                                const response = await api.get('/graph/overview', { params: { limit: 100 } });
                                                const data = response.data;

                                                // Convert to Cytoscape format (match fetchGraphData)
                                                const nodes = data.nodes.map((node: any) => ({
                                                    data: {
                                                        id: node.id,
                                                        label: node.name,
                                                        nodeType: node.type,
                                                        degree: node.degree || 0,
                                                        labels: node.labels || [],
                                                        variants: node.variants || []
                                                    }
                                                }));
                                                const edges = data.edges.map((edge: any, idx: number) => ({
                                                    data: {
                                                        id: `edge-${idx}`,
                                                        source: edge.source,
                                                        target: edge.target,
                                                        label: edge.relationship
                                                    }
                                                }));

                                                setElements([...nodes, ...edges]);
                                                setStats({ nodes: nodes.length, edges: edges.length });
                                                setSelectedNode(null);
                                            } catch (err) {
                                                console.error('Error hiding entity:', err);
                                            }
                                        }}
                                        className="px-3 py-1 text-sm rounded hover:opacity-80 transition-opacity flex items-center gap-1"
                                        style={{ backgroundColor: BRAND_COLORS.naranja, color: 'white' }}
                                        title="Ocultar esta entidad del grafo"
                                    >
                                        <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M13.875 18.825A10.05 10.05 0 0112 19c-4.478 0-8.268-2.943-9.543-7a9.97 9.97 0 011.563-3.029m5.858.908a3 3 0 114.243 4.243M9.878 9.878l4.242 4.242M9.88 9.88l-3.29-3.29m7.532 7.532l3.29 3.29M3 3l3.59 3.59m0 0A9.953 9.953 0 0112 5c4.478 0 8.268 2.943 9.543 7a10.025 10.025 0 01-4.132 5.411m0 0L21 21" />
                                        </svg>
                                        Ocultar
                                    </button>
                                )}
                            </div>
                            <button
                                onClick={() => {
                                    setSelectedNode(null);
                                    if (cyRef.current) {
                                        cyRef.current.nodes().removeClass('highlighted dimmed');
                                        cyRef.current.edges().removeClass('highlighted');
                                    }
                                }}
                                className="p-1 hover:bg-gray-100 rounded"
                            >
                                <XMarkIcon className="w-5 h-5" />
                            </button>
                        </div>

                        <div className="space-y-3">
                            <div>
                                <p className="text-xs text-gray-500 uppercase font-semibold">Nombre</p>
                                <p className="text-base font-medium break-words">{selectedNode.name}</p>
                            </div>

                            {selectedNode.degree !== undefined && selectedNode.degree > 0 && (
                                <div>
                                    <p className="text-xs text-gray-500 uppercase font-semibold">Frecuencia</p>
                                    <p className="text-sm font-medium" style={{ color: BRAND_COLORS.verdeOscuro }}>
                                        {selectedNode.degree} menciones en documentos
                                    </p>
                                </div>
                            )}

                            {/* Related Entities */}
                            {selectedNode.type === 'entity' && (
                                <div className="mt-4 border-t border-gray-200 pt-4">
                                    <p className="text-xs text-gray-500 uppercase font-semibold mb-2">
                                        Entidades Relacionadas
                                    </p>

                                    {loadingRelated ? (
                                        <div className="text-center py-2 text-sm text-gray-500">
                                            Cargando...
                                        </div>
                                    ) : relatedInfo.related_entities.length > 0 ? (
                                        <div className="space-y-1 max-h-32 overflow-y-auto">
                                            {relatedInfo.related_entities.map((entity, idx) => (
                                                <div
                                                    key={idx}
                                                    className="text-sm flex justify-between items-center p-1 hover:bg-gray-50 rounded cursor-pointer"
                                                    onClick={() => {
                                                        // Find and select this entity node
                                                        if (cyRef.current) {
                                                            const node = cyRef.current.nodes(`[id = "${entity.name}"]`);
                                                            if (node.length > 0) {
                                                                cyRef.current.center(node);
                                                                node.trigger('tap');
                                                            }
                                                        }
                                                    }}
                                                >
                                                    <span className="truncate">{entity.name}</span>
                                                    <span className="text-xs text-gray-400 ml-2">
                                                        {entity.shared_docs} docs
                                                    </span>
                                                </div>
                                            ))}
                                        </div>
                                    ) : (
                                        <p className="text-sm text-gray-500">
                                            No hay entidades relacionadas
                                        </p>
                                    )}
                                </div>
                            )}

                            {/* Tags/Keywords */}
                            {selectedNode.type === 'entity' && relatedInfo.tags.length > 0 && (
                                <div className="mt-4 border-t border-gray-200 pt-4">
                                    <p className="text-xs text-gray-500 uppercase font-semibold mb-2">
                                        Tags OCDE
                                    </p>
                                    <div className="flex flex-wrap gap-1">
                                        {relatedInfo.tags.map((tag, idx) => (
                                            <span
                                                key={idx}
                                                className="px-2 py-1 text-xs rounded"
                                                style={{
                                                    backgroundColor: BRAND_COLORS.verde + '20',
                                                    color: BRAND_COLORS.verdeOscuro
                                                }}
                                            >
                                                {tag}
                                            </span>
                                        ))}
                                    </div>
                                </div>
                            )}

                            {/* Documents Related to Entity */}
                            {selectedNode.type === 'entity' && (
                                <div className="mt-4 border-t border-gray-200 pt-4">
                                    <p className="text-xs text-gray-500 uppercase font-semibold mb-2">
                                        Documentos Relacionados ({documents.length})
                                    </p>

                                    {loadingDocs ? (
                                        <div className="text-center py-2 text-sm text-gray-500">
                                            Cargando...
                                        </div>
                                    ) : documents.length > 0 ? (
                                        <div className="space-y-2 max-h-64 overflow-y-auto">
                                            {documents.map((doc) => (
                                                <a
                                                    key={doc.doc_id}
                                                    href={doc.file_path.startsWith('http') ? doc.file_path : `http://localhost:8100/${doc.file_path}`}
                                                    target="_blank"
                                                    rel="noopener noreferrer"
                                                    className="block p-2 border border-gray-200 rounded hover:bg-gray-50 transition-colors"
                                                >
                                                    <p className="text-sm font-medium text-gray-900 line-clamp-2">
                                                        {doc.title}
                                                    </p>
                                                    <p className="text-xs text-gray-500 mt-1">
                                                        {doc.created_at ? new Date(doc.created_at).toLocaleDateString() : 'Fecha desconocida'}
                                                    </p>
                                                </a>
                                            ))}
                                        </div>
                                    ) : (
                                        <p className="text-sm text-gray-500">
                                            No hay documentos relacionados
                                        </p>
                                    )}
                                </div>
                            )}
                        </div>
                    </div>
                )}

                {/* Legend */}
                <div className="absolute bottom-4 left-4 bg-white bg-opacity-95 rounded-lg p-4 shadow-lg">
                    <p className="text-xs font-bold uppercase mb-3">Leyenda</p>
                    <div className="space-y-2">
                        <div className="flex items-center gap-2">
                            <div className="w-4 h-4 rounded-full" style={{ backgroundColor: BRAND_COLORS.azul }}></div>
                            <span className="text-sm">Documentos</span>
                        </div>
                        <div className="flex items-center gap-2">
                            <div className="w-4 h-4 rounded-full" style={{ backgroundColor: BRAND_COLORS.aguaMarina }}></div>
                            <span className="text-sm">Entidades</span>
                        </div>
                    </div>
                    <div className="mt-3 pt-3 border-t border-gray-200">
                        <p className="text-xs text-gray-600">
                            Click en un nodo para ver detalles<br />
                            Arrastra para mover<br />
                            Zoom con scroll
                        </p>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default GraphExplorer;
