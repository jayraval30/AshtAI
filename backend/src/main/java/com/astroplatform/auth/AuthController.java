package com.astroplatform.auth;

import com.astroplatform.auth.dto.AuthResponse;
import com.astroplatform.auth.dto.LoginRequest;
import com.astroplatform.auth.dto.RegisterRequest;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.Instant;
import java.util.Map;

/**
 * Authentication REST Controller.
 * Endpoints:
 * - POST /api/v1/auth/register
 * - POST /api/v1/auth/login
 * - POST /api/v1/auth/refresh
 * - POST /api/v1/auth/logout
 */
@RestController
@RequestMapping("/api/v1/auth")
public class AuthController {

    // TODO: Wire AuthService

    @PostMapping("/register")
    public ResponseEntity<AuthResponse> register(@Valid @RequestBody RegisterRequest request) {
        // TODO: Delegate user registration and token issuing
        return ResponseEntity.ok(new AuthResponse("dummy-access-token", "dummy-refresh-token", "Bearer", 3600, Instant.now().plusSeconds(3600)));
    }

    @PostMapping("/login")
    public ResponseEntity<AuthResponse> login(@Valid @RequestBody LoginRequest request) {
        // TODO: Authenticate credentials
        return ResponseEntity.ok(new AuthResponse("dummy-access-token", "dummy-refresh-token", "Bearer", 3600, Instant.now().plusSeconds(3600)));
    }

    @PostMapping("/refresh")
    public ResponseEntity<AuthResponse> refresh(@RequestBody Map<String, String> body) {
        // TODO: Validate refresh token and issue new access token
        return ResponseEntity.ok(new AuthResponse("new-dummy-access-token", "new-dummy-refresh-token", "Bearer", 3600, Instant.now().plusSeconds(3600)));
    }

    @PostMapping("/logout")
    public ResponseEntity<Map<String, String>> logout() {
        // TODO: Invalidate refresh token
        return ResponseEntity.ok(Map.of("message", "Logged out successfully"));
    }
}
