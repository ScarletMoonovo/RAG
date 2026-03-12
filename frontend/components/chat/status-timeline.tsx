import styles from "./status-timeline.module.css";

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
    <section className={styles.panelCard}>
      <div className={styles.sectionHeader}>
        <h2>阶段状态</h2>
        <span className={styles.sectionBadge}>流式</span>
      </div>
      <p className={styles.panelDescription}>通过后端状态事件观察检索、上下文整理和回答生成的完整进度。</p>
      <div className={styles.statusTimeline}>
        {items.map((item) => (
          <div
            key={item.key}
            className={`${styles.statusItem} ${item.active ? styles.statusItemActive : ""} ${item.completed ? styles.statusItemCompleted : ""}`}
          >
            <span className={styles.statusDot} />
            <span>{item.label}</span>
          </div>
        ))}
      </div>
    </section>
  );
}
