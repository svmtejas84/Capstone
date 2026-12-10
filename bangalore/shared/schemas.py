from __future__ import annotations

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class GrasterState(BaseModel):
	concentration: list[list[float]]
	wind_u: list[list[float]]
	wind_v: list[list[float]]
	source_spike: list[list[float]]
	timestamp: datetime


class RouteRequest(BaseModel):
	origin: tuple[float, float]
	destination: tuple[float, float]
	mode: Literal["jogger", "cyclist", "two_wheeler", "car"]
	departure_time: Optional[datetime] = None
	route_model: Literal["stpignn", "persistence", "stream"] | None = None
	# When supplied, these are the total commuters in the matching simulation,
	# including the requester in their selected mode.
	commuter_counts: dict[Literal["jogger", "cyclist", "two_wheeler", "car"], int] | None = None


class RouteScoreExplanation(BaseModel):
	base_score: float
	dose_contribution: float
	distance_contribution: float
	final_score: float


class NeuralModelExplanation(BaseModel):
	available: bool
	method: str
	target: str
	feature_attributions: dict[str, float] = Field(default_factory=dict)
	reason: Optional[str] = None


class RouteExplanation(BaseModel):
	route_score: RouteScoreExplanation
	neural_model: Optional[NeuralModelExplanation] = None


class RouteCandidate(BaseModel):
	id: str
	label: str = ""
	route: list[tuple[float, float]]
	node_ids: list[int]
	edge_toxicities: list[float] = Field(default_factory=list)
	distance_m: float
	travel_time_s: float
	mean_concentration_ug_m3: float
	max_concentration_ug_m3: float = 0.0
	dose_ug: float
	dose_vs_fastest_pct: Optional[float] = None
	time_above_limit_share: float = 0.0
	elevation_gain_m: float = 0.0
	capacity: int = 0
	assigned: dict[str, int] = Field(default_factory=dict)
	preference_rank: int
	recommended: bool
	explanation: RouteExplanation


class RouteResponse(BaseModel):
	route: list[tuple[float, float]]
	total_cost_w: float
	stake_hash: str
	stable_corridor_id: str
	matching_applied: bool = False
	simulated_commuter_counts: dict[str, int] = Field(default_factory=dict)
	route_capacities: dict[str, int] = Field(default_factory=dict)
	candidates: list[RouteCandidate] = Field(default_factory=list)
	unassigned_commuters: int = 0
	snap_distance_m: dict[str, float] = Field(default_factory=dict)
	compute_ms: float = 0.0
	data: dict[str, Any] = Field(default_factory=dict)
	model: dict[str, Any] = Field(default_factory=dict)
	cohort_note: Optional[str] = None


class AuditRecord(BaseModel):
	route: list[tuple[float, float]]
	env_seed: str
	timestamp: datetime
