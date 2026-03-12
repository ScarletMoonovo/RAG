import type { Metadata } from "next";
import { Fira_Code, Fira_Sans } from "next/font/google";
import type { ReactNode } from "react";

import { AppShell } from "@/components/layout/app-shell";

import "./globals.css";
import styles from "./layout.module.css";

/** 定义正文字体，统一整个工作台的阅读节奏。 */
const bodyFont = Fira_Sans({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-body",
  display: "swap"
});

/** 定义标题与数据字体，强化技术型界面的识别度。 */
const headingFont = Fira_Code({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-heading",
  display: "swap"
});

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
      <body className={`${bodyFont.variable} ${headingFont.variable} ${styles.body}`}>
        <AppShell>{children}</AppShell>
      </body>
    </html>
  );
}
