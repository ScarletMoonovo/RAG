import styles from "./source-list.module.css";

type SourceItem = {
  documentTitle: string;
  pageNo: number;
  snippet: string;
};

type SourceListProps = {
  sources: SourceItem[];
};

/**
 * 展示回答引用来源列表。
 */
export function SourceList({ sources }: SourceListProps) {
  return (
    <section className={styles.panelCard}>
      <div className={styles.sectionHeader}>
        <h2>引用来源</h2>
        <span className={styles.sectionBadge}>{sources.length} 条</span>
      </div>
      {sources.length === 0 ? (
        <div className={styles.emptyState}>回答完成后，命中的引用片段会展示在这里。</div>
      ) : (
        <div className={styles.sourceList}>
          {sources.map((sourceItem) => (
            <article key={`${sourceItem.documentTitle}-${sourceItem.pageNo}`} className={styles.sourceCard}>
              <div className={styles.sourceTitle}>
                {sourceItem.documentTitle} · 第 {sourceItem.pageNo} 页
              </div>
              <p>{sourceItem.snippet}</p>
            </article>
          ))}
        </div>
      )}
    </section>
  );
}
