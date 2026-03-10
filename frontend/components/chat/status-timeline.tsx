type StageItem = {
  key: string;
  label: string;
  active: boolean;
  completed: boolean;
};

type StatusTimelineProps = {
  items: StageItem[];
};

/**
 * 展示流式问答过程中的阶段状态。
 */
export function StatusTimeline({ items }: StatusTimelineProps) {
  return (
    <section className="panel-card">
      <div className="section-header">
        <h2>阶段状态</h2>
        <span className="section-badge">流式</span>
      </div>
      <div className="status-timeline">
        {items.map((item) => (
          <div
            key={item.key}
            className={`status-item${item.active ? " status-item-active" : ""}${item.completed ? " status-item-completed" : ""}`}
          >
            <span className="status-dot" />
            <span>{item.label}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
