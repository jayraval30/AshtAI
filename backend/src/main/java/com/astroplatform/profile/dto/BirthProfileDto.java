package com.astroplatform.profile.dto;

import java.time.LocalDate;
import java.time.LocalTime;
import java.util.UUID;

public record BirthProfileDto(
        UUID id,
        UUID userId,
        String name,
        LocalDate birthDate,
        LocalTime birthTime,
        String place,
        double latitude,
        double longitude,
        String timezone,
        String birthTimeAccuracy
) {}
