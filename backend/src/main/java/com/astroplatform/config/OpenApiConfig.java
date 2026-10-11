package com.astroplatform.config;

import io.swagger.v3.oas.models.OpenAPI;
import io.swagger.v3.oas.models.info.Info;
import io.swagger.v3.oas.models.info.License;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;

/**
 * OpenAPI 3 / Swagger documentation configuration.
 * Generates API contracts at /v3/api-docs and interactive UI at /swagger-ui/index.html.
 */
@Configuration
public class OpenApiConfig {

    // TODO: Add JWT Bearer SecurityScheme to OpenAPI specification

    @Bean
    public OpenAPI customOpenAPI() {
        return new OpenAPI()
                .info(new Info()
                        .title("Astro Platform API")
                        .version("1.0.0")
                        .description("Public and Orchestration REST API for Astro Platform")
                        .license(new License().name("Proprietary")));
    }
}
