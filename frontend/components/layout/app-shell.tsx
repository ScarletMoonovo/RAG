"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";

import styles from "./app-shell.module.css";

type AppShellProps = {
  children: ReactNode;
};

/**
 * 提供统一的应用外壳布局，承载导航与页面主体区域。
 */
export function AppShell({ children }: AppShellProps) {
  /** 读取当前路由路径，用于高亮激活菜单。 */
  const pathname = usePathname();
  /** 定义导航菜单数据，便于统一渲染页面入口。 */
  const navigationItems = [
    { href: "/", label: "项目总览", description: "查看工程骨架、能力覆盖与近期重点。" },
    { href: "/knowledge-bases", label: "知识库管理", description: "维护知识库、模型配置与索引状态。" },
    { href: "/documents", label: "文档管理", description: "上传文档、检查解析结果并触发重建索引。" },
    { href: "/chat", label: "问答工作台", description: "体验检索、生成与流式回答的完整链路。" }
  ];

  return (
    <div className={styles.appShell}>
      <aside className={styles.appSidebar}>
        <div className={styles.brandBlock}>
          <span className={styles.brandEyebrow}>RAG MVP</span>
          <h1 className={styles.brandTitle}>知识库问答系统</h1>
          <p className={styles.brandDescription}>第一阶段聚焦索引、检索、生成与流式问答闭环。</p>
        </div>
        <div className={styles.sidebarSectionLabel}>工作区导航</div>
        <nav className={styles.navigationList}>
          {navigationItems.map((navigationItem) => {
            /** 计算当前菜单是否处于激活状态。 */
            const isActive =
              navigationItem.href === "/"
                ? pathname === navigationItem.href
                : pathname === navigationItem.href || pathname.startsWith(`${navigationItem.href}/`);
            return (
              <Link
                key={navigationItem.href}
                aria-current={isActive ? "page" : undefined}
                className={`${styles.navigationLink} ${isActive ? styles.navigationLinkActive : ""}`}
                href={navigationItem.href}
              >
                <span className={styles.navigationLinkLabel}>{navigationItem.label}</span>
                <span className={styles.navigationLinkMeta}>{navigationItem.description}</span>
              </Link>
            );
          })}
        </nav>
        <section className={styles.sidebarCard}>
          <div className={styles.sidebarCardLabel}>当前阶段</div>
          <strong className={styles.sidebarCardTitle}>Phase 1 / 可运行骨架</strong>
          <p className={styles.sidebarCardDescription}>
            目标是先打通知识库、文档导入、索引构建与流式问答的最小闭环，再逐步补齐治理能力。
          </p>
          <div className={styles.sidebarTagRow}>
            <span className={styles.sidebarTag}>Next.js</span>
            <span className={styles.sidebarTag}>FastAPI</span>
            <span className={styles.sidebarTag}>PGVector</span>
          </div>
        </section>
      </aside>
      <main className={styles.appMain}>
        <div className={styles.appMainInner}>{children}</div>
      </main>
    </div>
  );
}
