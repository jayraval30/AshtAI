package com.astroplatform.profile.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.NotNull;
import java.time.LocalDate;
import java.time.LocalTime;

public record CreateBirthProfileRequest(
        @NotBlank String name,
        @NotNull LocalDate birthDate,
        @NotNull LocalTime birthTime,
        @NotBlank String place,
        double latitude,
        double longitude,
        @NotBlank String timezone,
        String birthTimeAccuracy
) {}
