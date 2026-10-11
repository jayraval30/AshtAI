package com.astroplatform.profile;

import com.astroplatform.profile.dto.BirthProfileDto;
import com.astroplatform.profile.dto.CreateBirthProfileRequest;
import jakarta.validation.Valid;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.*;

import java.time.LocalDate;
import java.time.LocalTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Birth Profiles & Places REST Controller.
 * Endpoints:
 * - POST|GET|PATCH|DELETE /api/v1/profiles
 * - GET /api/v1/places/search?q=
 */
@RestController
@RequestMapping("/api/v1")
public class BirthProfileController {

    private final PlaceService placeService;
    private final BirthProfileService birthProfileService;

    public BirthProfileController(PlaceService placeService, BirthProfileService birthProfileService) {
        this.placeService = placeService;
        this.birthProfileService = birthProfileService;
    }

    @PostMapping("/profiles")
    public ResponseEntity<BirthProfileDto> createProfile(@Valid @RequestBody CreateBirthProfileRequest request) {
        UUID mockUserId = UUID.randomUUID();
        return ResponseEntity.ok(birthProfileService.createProfile(mockUserId, request));
    }

    @GetMapping("/profiles")
    public ResponseEntity<List<BirthProfileDto>> getProfiles() {
        // TODO: Query profiles for current authenticated user
        return ResponseEntity.ok(List.of());
    }

    @GetMapping("/profiles/{id}")
    public ResponseEntity<BirthProfileDto> getProfile(@PathVariable UUID id) {
        // TODO: Query profile by id
        return ResponseEntity.ok(new BirthProfileDto(
                id, UUID.randomUUID(), "Dev Profile", LocalDate.of(1995, 5, 15),
                LocalTime.of(14, 30), "Ahmedabad, India", 23.0225, 72.5714, "Asia/Kolkata", "exact"
        ));
    }

    @PatchMapping("/profiles/{id}")
    public ResponseEntity<BirthProfileDto> updateProfile(@PathVariable UUID id, @RequestBody Map<String, Object> updates) {
        // TODO: Apply updates
        return ResponseEntity.ok(new BirthProfileDto(
                id, UUID.randomUUID(), "Updated Profile", LocalDate.of(1995, 5, 15),
                LocalTime.of(14, 30), "Ahmedabad, India", 23.0225, 72.5714, "Asia/Kolkata", "exact"
        ));
    }

    @DeleteMapping("/profiles/{id}")
    public ResponseEntity<Map<String, String>> deleteProfile(@PathVariable UUID id) {
        // TODO: Delete profile
        return ResponseEntity.ok(Map.of("message", "Profile deleted"));
    }

    @GetMapping("/places/search")
    public ResponseEntity<List<Map<String, Object>>> searchPlaces(@RequestParam("q") String query) {
        return ResponseEntity.ok(placeService.searchPlaces(query));
    }
}
