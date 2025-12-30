import React, { type ReactNode } from 'react';

interface CardProps {
    title?: string;
    children: ReactNode;
    className?: string;
    icon?: ReactNode;
}

const Card: React.FC<CardProps> = ({ title, children, className = '', icon }) => {
    return (
        <div className={`bg-white rounded-lg shadow-md p-6 ${className}`}>
            {title && (
                <div className="flex items-center gap-2 mb-4">
                    {icon && <div className="text-ruta-verde">{icon}</div>}
                    <h3 className="text-lg font-semibold text-ruta-verde-oscuro">{title}</h3>
                </div>
            )}
            {children}
        </div>
    );
};

export default Card;
