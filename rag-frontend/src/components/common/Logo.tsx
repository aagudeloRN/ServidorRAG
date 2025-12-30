import React from 'react';

interface LogoProps {
    variant?: 'light' | 'dark';
    size?: 'sm' | 'md' | 'lg';
    className?: string;
}

const Logo: React.FC<LogoProps> = ({ variant = 'dark', size = 'md', className = '' }) => {
    const sizes = {
        sm: 'h-8',
        md: 'h-12',
        lg: 'h-16',
    };

    const logoSrc = variant === 'light' ? '/logoBlanco.png' : '/logoNegro.png';

    return (
        <img
            src={logoSrc}
            alt="Ruta N"
            className={`${sizes[size]} ${className}`}
        />
    );
};

export default Logo;
