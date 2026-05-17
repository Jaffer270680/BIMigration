from typing import TypedDict, Optional, List, Any
from enum import Enum


class SourcePlatform(str, Enum):
    QLIKSENSE = "qliksense"
    COGNOS = "cognos"
    TABLEAU = "tableau"


class MigrationComplexity(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    UNSUPPORTED = "Unsupported"


class MigrationStrategy(str, Enum):
    DIRECT_MAP = "DirectMap"
    SEMI_AUTOMATED = "SemiAutomated"
    LLM_ASSISTED = "LLMAssisted"
    MANUAL = "Manual"


class AssetStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    VERIFIED = "verified"
    WARNING = "warning"
    FAILED = "failed"
    PUBLISHED = "published"
    ESCALATED = "escalated"


class AssetInventoryItem(TypedDict):
    id: str
    name: str
    type: str
    owner: str
    last_modified: str
    data_sources: List[str]
    calculated_fields: List[dict]
    visualisation_types: List[str]
    complexity: MigrationComplexity
    raw_metadata: dict


class MigrationTask(TypedDict):
    task_id: str
    asset_id: str
    asset_name: str
    strategy: MigrationStrategy
    complexity: MigrationComplexity
    classification: str
    estimated_duration_minutes: int
    dependencies: List[str]
    status: AssetStatus


class NormalisedMetadataIR(TypedDict):
    asset_id: str
    schema: dict        # tables, columns, data_types, relationships
    expressions: dict   # calculated_columns, measures, set_analysis
    visuals: List[dict]
    filters: List[dict]
    rls_rules: List[dict]


class VerificationScores(TypedDict):
    schema_fidelity: float
    dax_correctness: float
    visual_parity: float
    data_accuracy: float
    performance: float
    composite_score: float
    pass_threshold_met: bool
    dimensions_detail: dict


class HILRequest(TypedDict):
    hil_id: str
    asset_id: str
    trigger_reason: str
    llm_explanation: str
    recommended_action: str
    alternatives: List[str]
    source_expression: Optional[str]
    generated_dax: Optional[str]
    status: str


class PublishResult(TypedDict):
    asset_id: str
    workspace_id: str
    report_id: str
    dataset_id: str
    publish_url: str
    refresh_status: str
    published_at: str


class RemediationAction(TypedDict):
    action_type: str
    asset_id: str
    description: str
    before_artifact: str
    after_artifact: str
    score_delta: float
    timestamp: str


class MigrationState(TypedDict):
    # Run identifiers
    migration_id: str
    migration_name: str
    source_platform: SourcePlatform
    target_workspace_id: str
    publish_mode: str

    # Source credentials (redacted in logs)
    source_credentials: dict

    # Agent 01: Assessment
    asset_inventory: List[AssetInventoryItem]
    assessment_summary: dict
    unsupported_patterns: List[str]

    # Agent 03: Planner
    migration_plan: List[MigrationTask]
    dependency_graph: dict
    total_eta_minutes: int

    # Agent 04: Classification
    classification_results: dict  # asset_id -> classification category

    # Current asset being processed
    current_task: Optional[MigrationTask]
    retry_count: int

    # Agent 05a: Metadata Extraction
    metadata_ir: Optional[NormalisedMetadataIR]

    # Agent 05b: Model Creation
    model_artifacts: dict  # asset_id -> {tmdl: str, dax_measures: List, m_scripts: List}

    # Agent 05c: Report Creation
    report_artifacts: dict  # asset_id -> report_json

    # Agent 06: Verification
    verification_scores: dict  # asset_id -> VerificationScores
    verification_history: List[dict]

    # Agent 07: Remediation
    remediation_log: List[RemediationAction]

    # Agent 02: HIL
    hil_queue: List[HILRequest]

    # Agent 08: Publish
    publish_results: List[PublishResult]

    # Agent 09: Summary
    migration_summary: Optional[dict]

    # Audit
    audit_entries: List[dict]

    # SSE event stream
    events: List[dict]
