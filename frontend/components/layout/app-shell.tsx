import Link from "next/link";
import type { ReactNode } from "react";

type AppShellProps = {
  children: ReactNode;
};

/**
 * 提供统一的应用外壳布局，承载导航与页面主体区域。
 */
export function AppShell({ children }: AppShellProps) {
  /** 定义导航菜单数据，便于统一渲染页面入口。 */
  const navigationItems = [
    { href: "/", label: "项目总览" },
    { href: "/knowledge-bases", label: "知识库管理" },
    { href: "/documents", label: "文档管理" },
    { href: "/chat", label: "问答工作台" }
  ];

  return (
    <div className="app-shell">
      <aside className="app-sidebar">
        <div className="brand-block">
          <span className="brand-eyebrow">RAG MVP</span>
          <h1 className="brand-title">知识库问答系统</h1>
          <p className="brand-description">第一阶段聚焦索引、检索、生成与流式问答闭环。</p>
        </div>
        <nav className="navigation-list">
          {navigationItems.map((navigationItem) => (
            <Link key={navigationItem.href} className="navigation-link" href={navigationItem.href}>
              {navigationItem.label}
            </Link>
          ))}
        </nav>
      </aside>
      <main className="app-main">{children}</main>
    </div>
  );
}
