import type { Config } from 'tailwindcss';

const config: Config = {
    content: [
        './app/**/*.{js,ts,jsx,tsx}',
        './components/**/*.{js,ts,jsx,tsx}',
    ],
    theme: {
        extend: {
            colors: {
                brand: {
                    50: '#eff6ff',
                    100: '#dbeafe',
                    200: '#bfdbfe',
                    300: '#93c5fd',
                    400: '#60a5fa',
                    500: '#3b82f6',
                    600: '#2563eb',
                    700: '#1d4ed8',
                    800: '#1e40af',
                    900: '#1e3a8a',
                },
                surface: {
                    primary: '#0a0e17',
                    secondary: '#111827',
                    card: '#1a2332',
                    input: '#0f172a',
                },
                border: {
                    DEFAULT: '#1e293b',
                    focus: '#3b82f6',
                },
            },
            fontFamily: {
                sans: ['Segoe UI', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
                mono: ['Cascadia Code', 'Fira Code', 'Consolas', 'monospace'],
            },
        },
    },
    plugins: [],
};

export default config;
