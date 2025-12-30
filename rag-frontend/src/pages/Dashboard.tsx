import React, { useEffect, useState } from 'react';
import { telemetryAPI } from '../services/api';
import type { TelemetryOverview, CostByService } from '../types';
import Card from '../components/common/Card';
import {
    CurrencyDollarIcon,
    ChatBubbleLeftRightIcon,
    DocumentTextIcon,
    ChartBarIcon
} from '@heroicons/react/24/outline';
import { PieChart, Pie, Cell, ResponsiveContainer, Legend, Tooltip } from 'recharts';

const Dashboard: React.FC = () => {
    const [overview, setOverview] = useState<TelemetryOverview | null>(null);
    const [costsByService, setCostsByService] = useState<CostByService[]>([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        loadTelemetry();
    }, []);

    const loadTelemetry = async () => {
        try {
            setLoading(true);
            const [overviewRes, costsRes] = await Promise.all([
                telemetryAPI.getOverview(),
                telemetryAPI.getCostsByService(),
            ]);
            setOverview(overviewRes.data);
            setCostsByService(costsRes.data);
        } catch (error) {
            console.error('Error loading telemetry:', error);
        } finally {
            setLoading(false);
        }
    };

    const COLORS = ['#c0d400', '#00b8a3', '#0068ff', '#ffca00'];

    const KPICard = ({ title, value, icon: Icon, color }: any) => (
        <Card className="bg-gradient-to-br from-white to-gray-50">
            <div className="flex items-center justify-between">
                <div>
                    <p className="text-sm text-gray-600 mb-1">{title}</p>
                    <p className={`text-3xl font-bold ${color}`}>{value}</p>
                </div>
                <Icon className={`w-12 h-12 ${color}`} />
            </div>
        </Card>
    );

    if (loading) {
        return (
            <div className="flex items-center justify-center h-64">
                <div className="text-lg text-gray-500">Cargando telemetría...</div>
            </div>
        );
    }

    return (
        <div className="space-y-6">
            <div>
                <h1 className="text-3xl font-bold text-ruta-verde-oscuro mb-2">
                    Dashboard de Telemetría
                </h1>
                <p className="text-gray-600">
                    Monitoreo en tiempo real del rendimiento del sistema, costos de operación y estadísticas de uso de los servicios RAG y LLM.
                </p>
            </div>

            {/* KPIs */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
                <KPICard
                    title="Costo Total"
                    value={`$${overview?.total_cost.toFixed(4) || '0.00'}`}
                    icon={CurrencyDollarIcon}
                    color="text-ruta-verde"
                />
                <KPICard
                    title="Queries Hoy"
                    value={overview?.queries_today || 0}
                    icon={ChatBubbleLeftRightIcon}
                    color="text-ruta-azul"
                />
                <KPICard
                    title="Docs Procesados"
                    value={overview?.docs_processed || 0}
                    icon={DocumentTextIcon}
                    color="text-ruta-agua"
                />
                <KPICard
                    title="Ahorro Promedio"
                    value={`${((overview?.avg_savings || 0) * 100).toFixed(0)}%`}
                    icon={ChartBarIcon}
                    color="text-ruta-amarillo"
                />
            </div>

            {/* Cost Distribution */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                <Card title="Costos por Servicio">
                    <ResponsiveContainer width="100%" height={300}>
                        <PieChart>
                            <Pie
                                data={costsByService}
                                cx="50%"
                                cy="50%"
                                labelLine={false}
                                label={({ service, cost }: any) => `${service}: $${cost.toFixed(4)}`}
                                outerRadius={80}
                                fill="#8884d8"
                                dataKey="cost"
                            >
                                {costsByService.map((_entry, index) => (
                                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                ))}
                            </Pie>
                            <Tooltip />
                            <Legend />
                        </PieChart>
                    </ResponsiveContainer>
                </Card>

                <Card title="Desglose de Servicios">
                    <div className="space-y-3">
                        {costsByService.map((service, index) => (
                            <div key={service.service} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                                <div className="flex items-center gap-3">
                                    <div
                                        className="w-4 h-4 rounded-full"
                                        style={{ backgroundColor: COLORS[index % COLORS.length] }}
                                    />
                                    <div>
                                        <p className="font-medium text-ruta-verde-oscuro">{service.service}</p>
                                        <p className="text-sm text-gray-600">{service.calls} llamadas</p>
                                    </div>
                                </div>
                                <div className="text-right">
                                    <p className="font-bold text-ruta-verde">${service.cost.toFixed(4)}</p>
                                    <p className="text-xs text-gray-500">
                                        ${(service.cost / service.calls).toFixed(6)}/llamada
                                    </p>
                                </div>
                            </div>
                        ))}
                    </div>
                </Card>
            </div>

            {/* Savings Info */}
            <Card title="Estrategia Híbrida de Ahorro" icon={<ChartBarIcon className="w-6 h-6" />}>
                <div className="prose max-w-none">
                    <p className="text-gray-700">
                        Nuestro sistema utiliza una <span className="font-semibold text-ruta-verde">estrategia híbrida</span> que
                        combina modelos locales (Qwen 2.5 7B) para tareas de preprocesamiento y descomposición,
                        con modelos hosted (GPT-4o-mini) solo cuando es necesario.
                    </p>
                    <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mt-4">
                        <div className="bg-green-50 p-4 rounded-lg">
                            <p className="text-sm text-gray-600">Query API</p>
                            <p className="text-2xl font-bold text-green-600">80%</p>
                            <p className="text-xs text-gray-500">ahorro vs OpenAI solo</p>
                        </div>
                        <div className="bg-blue-50 p-4 rounded-lg">
                            <p className="text-sm text-gray-600">Worker</p>
                            <p className="text-2xl font-bold text-blue-600">40%</p>
                            <p className="text-xs text-gray-500">ahorro con GPT-4o-mini</p>
                        </div>
                        <div className="bg-purple-50 p-4 rounded-lg">
                            <p className="text-sm text-gray-600">Ingestion</p>
                            <p className="text-2xl font-bold text-purple-600">100%</p>
                            <p className="text-xs text-gray-500">gratis con Qwen local</p>
                        </div>
                    </div>
                </div>
            </Card>
        </div >
    );
};

export default Dashboard;
