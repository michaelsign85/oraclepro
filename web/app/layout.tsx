import type { Metadata } from 'next';
import './globals.css';

export const metadata: Metadata = {
    title: 'Oracle Pro — Trading com IA',
    description: 'Sistema de trading automatizado com inteligência artificial',
};

export default function RootLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <html lang="pt-br">
            <body>{children}</body>
        </html>
    );
}
