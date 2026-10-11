package com.astroplatform.user.dto;

import java.time.Instant;
import java.util.UUID;

public record UserDto(
        UUID id,
        String email,
        String language,
        String plan,
        Instant createdAt
) {}
