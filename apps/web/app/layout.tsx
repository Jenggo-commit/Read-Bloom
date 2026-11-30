import type { Metadata } from "next";
export const metadata: Metadata = { title: "Read Bloom", description: "Read your PDFs as beautiful books." };
export default function Layout({ children }: { children: React.ReactNode }) { return <html lang="en"><body>{children}</body></html>; }
