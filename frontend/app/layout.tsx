import type { Metadata } from "next";
import type { ReactNode } from "react";

import { AppShell } from "@/components/layout/app-shell";

import "./globals.css";

export const metadata: Metadata = {
  title: "RAG 知识库问答系统",
  description: "第一阶段项目骨架，覆盖知识库管理、文档管理与流式问答界面。"
};

type RootLayoutProps = {
  children: ReactNode;
};

/**
 * 定义应用根布局，用于包裹统一导航和全局样式。
 */
export default function RootLayout({ children }: RootLayoutProps) {
  return (
    <html lang="zh-CN">
      <body>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
