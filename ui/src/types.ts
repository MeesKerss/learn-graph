export interface ExamProjection {
  estimated_grade: number;
  max_grade: number;
  pass_grade: number | null;
  estimated_points: number;
  total_points: number;
  base_grade: number;
}

export interface OverviewMetrics {
  overall_mastery_pct: number;
  calibration_pct: number | null;
  avg_freshness_pct: number | null;
  total_mapped_nodes: number;
  mastered_nodes: number;
  shaky_nodes: number;
  open_misconceptions_count: number;
  retests_due_count: number;
  total_attempts: number;
  sessions_count: number;
  ledger_warnings: number;
  exam_projection: ExamProjection | null;
}

export interface StrandSummary {
  slug: string;
  title: string;
  description: string;
  source: string;
  goal: string;
  order: number;
  exam_weight: number | null;
  target_nodes: number;
  mapped_nodes: number;
  mastery_pct: number;
  coverage_pct: number;
  rank: string;
  counts: {
    mastered: number;
    shaky: number;
    misconception: number;
    gap: number;
    unexplored: number;
  };
  floor: string;
  ceiling: string;
  misconceptions_text: string;
  open_misconceptions_count: number;
  retests_due_count: number;
}

export interface AttemptHistoryItem {
  date: string;
  session: string;
  kind: string;
  verdict: string | null;
  confidence: number | null;
  level: string | null;
  hint_level: number | null;
  miss: string | null;
  note: string;
}

export interface GraphNode {
  slug: string;
  strand: string;
  statement: string;
  follows: string[];
  supports: string[];
  source: string;
  seen: string[];
  level: string;
  status: "mastered" | "shaky" | "misconception" | "gap" | "unexplored";
  base_score: number;
  effective_score: number;
  freshness_pct: number | null;
  stability_days: number | null;
  days_since_pass: number | null;
  in_retest_queue: boolean;
  needs_refresh: boolean;
  has_open_misconception: boolean;
  misconception_note: string;
  attempt_count: number;
  latest_verdict: string | null;
  latest_confidence: number | null;
  latest_date: string | null;
  history: AttemptHistoryItem[];
}

export interface GraphEdge {
  source: string;
  target: string;
  kind: "follows" | "supports";
}

export interface MisconceptionItem {
  node: string;
  strand: string;
  confidence: number | null;
  note: string;
  statement: string;
}

export interface RetestAlert {
  node: string;
  strand: string;
  effective_score: number;
  freshness_pct: number | null;
  in_retest_queue: boolean;
  reason: string;
}

export interface CalibrationBucket {
  label: string;
  count: number;
  avg_confidence_pct: number | null;
  actual_accuracy_pct: number | null;
}

export interface CalibrationData {
  score_pct: number | null;
  sample_count: number;
  quadrants: {
    well_grounded: number;
    under_confident: number;
    honest_gap: number;
    overconfident_trap: number;
  };
  buckets: CalibrationBucket[];
}

export interface ActivityPoint {
  date: string;
  total: number;
  correct: number;
}

export interface SessionItem {
  slug: string;
  title: string;
  date: string;
  status: string;
  goal: string;
  question_count: number;
  file_path: string;
  file_uri: string;
}

export interface WorkspaceRef {
  path: string;
  name: string;
}

export interface DashboardState {
  empty?: boolean;
  error?: string | null;
  workspaces?: WorkspaceRef[];
  workspace_path?: string;
  learn_root?: string;
  subject?: string;
  curriculum_status?: string;
  profile_summary?: string;
  suggested_next?: string;
  generated_at?: string;
  overview?: OverviewMetrics;
  strands?: StrandSummary[];
  nodes?: GraphNode[];
  edges?: GraphEdge[];
  open_misconceptions?: MisconceptionItem[];
  retest_alerts?: RetestAlert[];
  calibration?: CalibrationData;
  activity?: ActivityPoint[];
  sessions?: SessionItem[];
  feedback_items?: string[];
}
