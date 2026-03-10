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
    <section className="panel-card">
      <div className="section-header">
        <h2>引用来源</h2>
        <span className="section-badge">{sources.length} 条</span>
      </div>
      <div className="source-list">
        {sources.map((sourceItem) => (
          <article key={`${sourceItem.documentTitle}-${sourceItem.pageNo}`} className="source-card">
            <div className="source-title">
              {sourceItem.documentTitle} · 第 {sourceItem.pageNo} 页
            </div>
            <p>{sourceItem.snippet}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
