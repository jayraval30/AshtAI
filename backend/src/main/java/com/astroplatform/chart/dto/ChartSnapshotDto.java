package com.astroplatform.chart.dto;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

public record ChartSnapshotDto(
        UUID id,
        UUID profileId,
        String engineVersion,
        Map<String, Object> chartData,
        Instant createdAt
) {}
