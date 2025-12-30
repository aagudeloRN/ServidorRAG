import React, { useState } from 'react';
import Button from './Button';
import { MagnifyingGlassIcon, XMarkIcon } from '@heroicons/react/24/outline';

interface SearchFilters {
    title: string;
    author: string;
    yearFrom: string;
    yearTo: string;
    keywords: string;
    status: string;
}

interface SearchPanelProps {
    onSearch: (filters: SearchFilters) => void;
    onClear: () => void;
}

const SearchPanel: React.FC<SearchPanelProps> = ({ onSearch, onClear }) => {
    const [filters, setFilters] = useState<SearchFilters>({
        title: '',
        author: '',
        yearFrom: '',
        yearTo: '',
        keywords: '',
        status: ''
    });

    const handleSearch = (e: React.FormEvent) => {
        e.preventDefault();
        onSearch(filters);
    };

    const handleClear = () => {
        const emptyFilters = {
            title: '',
            author: '',
            yearFrom: '',
            yearTo: '',
            keywords: '',
            status: ''
        };
        setFilters(emptyFilters);
        onClear();
    };

    const hasFilters = Object.values(filters).some(val => val !== '');

    return (
        <div className="bg-white rounded-lg shadow-md p-6 mb-6">
            <div className="flex items-center justify-between mb-4">
                <h3 className="text-lg font-semibold text-ruta-verde-oscuro flex items-center gap-2">
                    <MagnifyingGlassIcon className="w-5 h-5" />
                    Búsqueda Avanzada
                </h3>
                {hasFilters && (
                    <button
                        onClick={handleClear}
                        className="text-sm text-gray-600 hover:text-ruta-verde-oscuro flex items-center gap-1"
                    >
                        <XMarkIcon className="w-4 h-4" />
                        Limpiar filtros
                    </button>
                )}
            </div>

            <form onSubmit={handleSearch} className="space-y-4">
                {/* Row 1: Title and Author */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Título
                        </label>
                        <input
                            type="text"
                            placeholder="Buscar por título..."
                            value={filters.title}
                            onChange={(e) => setFilters({ ...filters, title: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Autor
                        </label>
                        <input
                            type="text"
                            placeholder="Corporativo o individual..."
                            value={filters.author}
                            onChange={(e) => setFilters({ ...filters, author: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                        />
                    </div>
                </div>

                {/* Row 2: Year and Keywords */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Año
                        </label>
                        <input
                            type="number"
                            placeholder="Ej: 2024"
                            value={filters.yearFrom}
                            onChange={(e) => setFilters({ ...filters, yearFrom: e.target.value, yearTo: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                        />
                    </div>

                    <div>
                        <label className="block text-sm font-medium text-gray-700 mb-1">
                            Keyword
                        </label>
                        <input
                            type="text"
                            placeholder="Ej: Inteligencia Artificial"
                            value={filters.keywords}
                            onChange={(e) => setFilters({ ...filters, keywords: e.target.value })}
                            className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-ruta-verde"
                        />
                    </div>
                </div>

                {/* Submit Button */}
                <div className="flex gap-2 pt-2">
                    <Button type="submit" variant="primary" className="flex-1">
                        <MagnifyingGlassIcon className="w-4 h-4 mr-2" />
                        Buscar
                    </Button>
                </div>
            </form>
        </div>
    );
};

export default SearchPanel;
