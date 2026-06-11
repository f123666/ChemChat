import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "ChemChat",
  description: "Chemical formula recognition chat workspace",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="zh-CN">
      <body>{children}</body>
    </html>
  );
}
