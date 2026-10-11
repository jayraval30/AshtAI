package com.astroplatform.user;

import com.astroplatform.user.dto.UpdateUserRequest;
import com.astroplatform.user.dto.UserDto;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.Map;
import java.util.UUID;

/**
 * User account management REST Controller.
 * Endpoints:
 * - GET /api/v1/me
 * - PATCH /api/v1/me
 * - GET /api/v1/me/export
 * - DELETE /api/v1/me
 */
@RestController
@RequestMapping("/api/v1/me")
public class UserController {

    // TODO: Wire UserService, DataExportService, AccountDeletionService

    @GetMapping
    public ResponseEntity<UserDto> getMe() {
        // TODO: Retrieve current authenticated user
        return ResponseEntity.ok(new UserDto(UUID.randomUUID(), "dev@astroplatform.com", "en", "pro", Instant.now()));
    }

    @PatchMapping
    public ResponseEntity<UserDto> updateMe(@RequestBody UpdateUserRequest request) {
        // TODO: Update user preferences
        return ResponseEntity.ok(new UserDto(UUID.randomUUID(), "dev@astroplatform.com", request.language(), "pro", Instant.now()));
    }

    @GetMapping("/export")
    public ResponseEntity<Map<String, Object>> exportData() {
        // TODO: Stream all user profiles, predictions, and history (GDPR right to portability)
        return ResponseEntity.ok(Map.of("status", "export_generated", "data", Map.of()));
    }

    @DeleteMapping
    public ResponseEntity<Map<String, String>> deleteAccount() {
        // TODO: Complete account deletion (GDPR right to erasure)
        return ResponseEntity.ok(Map.of("message", "Account deletion scheduled"));
    }
}
