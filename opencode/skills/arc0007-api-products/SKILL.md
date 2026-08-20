---
name: arc0007-api-products
description: Rules for designing, implementing, and reviewing API Products in Svenska Spel SpelTech microservices — RESTful conventions, protocols, versioning, discovery, and API governance.
---

## When to Apply

Apply this skill whenever you are designing, implementing, reviewing, or documenting HTTP/gRPC/WebSocket/static/streaming interfaces exposed by a microservice in the Svenska Spel SpelTech ecosystem. Use it for new APIs, API changes, versioning decisions, gateway/ingress design, and security/rate-limiting controls.

## Rules

1. **Treat each microservice's HTTP endpoints as an API Product.**
   - A microservice's exposed endpoints are its API Product and must be designed as a product interface.

2. **Keep API Products strictly service-local and isolated.**
   - Do **not** share API Products across microservices.
   - Do **not** share ingress gateways across microservices.
   - Do **not** share feature domains across microservices.
   - Do **not** share API documentation across microservices.

3. **Ensure API Product self-containment.**
   - Each API Product must be logically and technologically isolated.
   - Dependencies must not break service ownership boundaries.

4. **Align API Product and Data Product models when both are exposed by one microservice.**
   - If a microservice exposes both interfaces, they must expose the same data model.

5. **Include mandatory API Product capabilities.**
   - Endpoints must be encrypted over TLS.
   - Service discovery metadata must include an OpenAPI Specification.
   - API Discovery must describe usage, capabilities, and limitations.
   - Apply per-client and/or per-end-user rate limiting and access control where applicable.

6. **Follow RESTful conventions for REST interfaces.**
   - Represent resources as JSON.
   - Use HTTP verbs: `GET`, `LIST`, `PUT`, `POST`, `DELETE`.
   - Return correct HTTP response status codes.

7. **Use only supported protocol patterns and secure transport.**
   - HTTPS RESTful (JSON) as the primary format for structured data.
   - HTTPS gRPC (Protocol Buffers) as a complementary structured format.
   - HTTPS static content for CDN/unstructured data.
   - HTTPS content streaming for binary upload/download streams.
   - Secure WebSocket (`WSS` + JSON) for duplex and pub/sub messaging.

8. **Apply explicit API versioning in URIs from v1 onward.**
   - Every published version, including the first, must include version in endpoint URIs.
   - Never provide shorthand unversioned URIs that imply "latest."

9. **Create a new API version for breaking or behavior-changing changes.**
   - Version bump is required when:
     - Renaming or removing endpoint/parameter/property.
     - Changing optional fields/params to required.
     - Changing data format or data type.
     - Fixing a bug that changes intended behavior.

10. **Do not create a new version for additive, backward-compatible changes.**
    - No version bump needed when:
      - Adding new endpoints.
      - Adding optional parameters.
      - Fixing bugs that do not affect intended behavior.

11. **Publish documentation/specs for every version.**
    - Each published API version must have available specifications and documentation.

12. **Design and review north/south topology with three layers and clear responsibilities.**
    - **Layer 1: API Integration Gateway** — external exposure, documentation, authN/authZ mitigation, rate limiting.
    - **Layer 2: Microservice API Ingress** — trust boundary, interface exposure, circuit breaking, role/scope authorization.
    - **Layer 3: Microservice Components** — business logic, detailed authorization, implicit intra-service trust.

13. **Enforce Zero Trust for API consumers.**
    - All API traffic must use SSL/TLS encryption.
    - All clients and end users must be authenticated and authorized.

## Examples

- **Versioning URI**
  - Do: `/api/v1/bets/{betId}` and `/api/v2/bets/{betId}`
  - Don't: `/api/bets/{betId}` (implicit latest)

- **Breaking change handling**
  - Do: Introduce `/v2` when changing `stake` from optional to required.
  - Don't: Make `stake` required in `/v1` without version bump.

- **Backward-compatible evolution**
  - Do: Add optional query param `?includeDetails=true` in existing version.
  - Don't: Create `/v2` only for adding an optional parameter.

- **Service boundaries**
  - Do: Each microservice owns its own ingress and API docs.
  - Don't: Reuse one shared ingress and one shared API product spec for multiple services.

- **Protocol choice**
  - Do: Use HTTPS REST/JSON for standard resource APIs; use WSS for duplex pub/sub.
  - Don't: Use insecure `ws://` or non-TLS HTTP endpoints.

- **Security controls**
  - Do: Authenticate caller identity, authorize scopes/roles, and rate limit per client/end user.
  - Don't: Trust external callers because they are inside a private network.

## References

- [ARC0007 - API Products](https://svenskaspel.atlassian.net/wiki/spaces/SSS/pages/262847454/Published)
