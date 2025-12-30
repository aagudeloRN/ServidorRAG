import React from 'react';
import { Link, useLocation } from 'react-router-dom';
import Logo from '../common/Logo';
import { useAuth } from '../../contexts/AuthContext';
import {
    DocumentTextIcon,
    ChartBarIcon,
    ChatBubbleLeftRightIcon,
    ArrowRightOnRectangleIcon,
    CloudArrowUpIcon,
    CircleStackIcon
} from '@heroicons/react/24/outline';

const Header: React.FC = () => {
    const { user, logout } = useAuth();
    const location = useLocation();

    const navigation = [
        { name: 'Repositorio', path: '/curation', icon: DocumentTextIcon, public: true },
        { name: 'Subir', path: '/upload', icon: CloudArrowUpIcon, public: false },
        { name: 'Telemetría', path: '/dashboard', icon: ChartBarIcon, public: false },
        { name: 'Consultas', path: '/chat', icon: ChatBubbleLeftRightIcon, public: true },
    ];

    const filteredNav = navigation.filter(item => item.public || user);

    return (
        <header className="bg-ruta-verde-oscuro text-white shadow-lg">
            <div className="container mx-auto px-4">
                <div className="flex items-center justify-between h-16">
                    {/* Logo */}
                    <Link to="/" className="flex items-center gap-3">
                        <Logo variant="light" size="md" />
                        <div className="hidden md:block">
                            <h1 className="text-xl font-bold">Sistema RAG</h1>
                            <p className="text-xs text-gray-300">Innovación y Conocimiento</p>
                        </div>
                    </Link>

                    {/* Navigation */}
                    <nav className="flex items-center gap-1">
                        {filteredNav.map((item) => {
                            const Icon = item.icon;
                            const isActive = location.pathname === item.path;

                            return (
                                <Link
                                    key={item.path}
                                    to={item.path}
                                    className={`
                    flex items-center gap-2 px-4 py-2 rounded-lg transition-colors
                    ${isActive
                                            ? 'bg-ruta-verde text-ruta-verde-oscuro'
                                            : 'text-white hover:bg-white/10'
                                        }
                  `}
                                >
                                    <Icon className="w-5 h-5" />
                                    <span className="hidden md:inline font-medium">{item.name}</span>
                                </Link>
                            );
                        })}
                    </nav>

                    {/* User Menu */}
                    <div className="flex items-center gap-4">
                        {user ? (
                            <>
                                <div className="hidden md:block text-right">
                                    <p className="text-sm font-medium">{user.username}</p>
                                    <p className="text-xs text-gray-300">{user.role}</p>
                                </div>
                                <button
                                    onClick={logout}
                                    className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                                    title="Cerrar sesión"
                                >
                                    <ArrowRightOnRectangleIcon className="w-5 h-5" />
                                </button>
                            </>
                        ) : (
                            <Link
                                to="/login"
                                className="px-4 py-2 bg-ruta-verde text-ruta-verde-oscuro rounded-lg font-medium hover:bg-opacity-90 transition-colors"
                            >
                                Iniciar Sesión
                            </Link>
                        )}
                    </div>
                </div>
            </div>
        </header>
    );
};

export default Header;
