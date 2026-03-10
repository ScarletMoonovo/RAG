import { knowledgeBaseItems } from "@/lib/mock-data";

/**
 * 展示知识库管理页骨架。
 */
export default function KnowledgeBasesPage() {
  return (
    <div className="page-stack">
      <section className="hero-card">
        <h1 className="hero-title">知识库管理</h1>
        <p className="hero-description">本页面用于查看知识库列表、默认模型配置和当前生效索引版本，后续将接入创建、编辑与权限配置能力。</p>
      </section>

      <section className="table-card">
        <div className="section-header">
          <h2>知识库列表</h2>
          <span className="section-badge">演示数据</span>
        </div>
        <div className="table-list">
          {knowledgeBaseItems.map((knowledgeBaseItem) => (
            <div key={knowledgeBaseItem.id} className="table-row">
              <div>
                <div className="row-title">{knowledgeBaseItem.name}</div>
                <div className="row-muted">{knowledgeBaseItem.description}</div>
              </div>
              <div>
                <div className="row-muted">默认 Provider</div>
                <div>{knowledgeBaseItem.provider}</div>
              </div>
              <div>
                <div className="row-muted">默认模型</div>
                <div>{knowledgeBaseItem.modelName}</div>
              </div>
              <div>
                <div className="row-muted">生效索引</div>
                <div>v{knowledgeBaseItem.activeIndexVersion}</div>
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
