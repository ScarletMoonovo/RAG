import { documentItems } from "@/lib/mock-data";

/**
 * 展示文档管理页骨架。
 */
export default function DocumentsPage() {
  return (
    <div className="page-stack">
      <section className="hero-card">
        <h1 className="hero-title">文档管理</h1>
        <p className="hero-description">本页面用于查看文档解析状态、索引状态、切片数量和更新时间，后续将接入上传、重建索引与失败详情能力。</p>
      </section>

      <section className="table-card">
        <div className="section-header">
          <h2>文档列表</h2>
          <span className="section-badge">独立页面</span>
        </div>
        <div className="table-list">
          {documentItems.map((documentItem) => (
            <div key={documentItem.id} className="table-row">
              <div>
                <div className="row-title">{documentItem.title}</div>
                <div className="row-muted">{documentItem.knowledgeBaseName}</div>
              </div>
              <div>
                <div className="row-muted">解析状态</div>
                <span className="status-chip status-chip-success">{documentItem.parseStatus}</span>
              </div>
              <div>
                <div className="row-muted">索引状态</div>
                <span
                  className={`status-chip ${
                    documentItem.indexStatus === "已索引" ? "status-chip-success" : "status-chip-warning"
                  }`}
                >
                  {documentItem.indexStatus}
                </span>
              </div>
              <div>
                <div className="row-muted">切片数量 / 更新时间</div>
                <div>{documentItem.chunkCount} / {documentItem.updatedAt}</div>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
