# Project Development Instructions

## 1. Core Principles

* Prioritize code reuse, maintainability, consistency, and clean architecture.
* Before implementing anything, inspect the existing codebase for reusable functionality.
* Extend or enhance existing implementations instead of creating new, similar implementations.
* Avoid duplicated logic, redundant APIs, unnecessary components, and unnecessary dependencies.
* Keep the code organized and modular, with clear responsibilities for each file.
* Make focused changes and avoid modifying unrelated functionality.
* Follow the existing technology stack and established project conventions.

## 2. API Management

* Maintain a centralized, well-organized API layer.
* Group related API functions by functional domain. For example:

  * `productApi`
  * `userApi`
  * `categoryApi`
  * `uploadApi`
* Keep APIs for the same domain together in a dedicated file or module.
* Before creating a new API function, search for an existing function that provides similar functionality.
* If an existing API can be extended to support new requirements, enhance it instead of creating a duplicate.
* Reuse existing APIs wherever possible. If multiple UI components require the same backend functionality, they should call the same API implementation.
* Keep API calls out of UI components when the project architecture supports a dedicated API layer.
* Avoid duplicating HTTP request logic, authentication handling, error handling, and response processing.
* Keep API responsibilities clear and avoid creating multiple endpoints or client functions that perform essentially the same operation.

### API Documentation

Every API function must have a concise comment describing:

* **Purpose:** What the API does.
* **Input:** Parameters, expected types, and relevant constraints.
* **Output:** Return type and the structure of the returned data.
* **Errors:** Important error conditions when relevant.

Use the project's existing documentation conventions. Prefer accurate TypeScript types and interfaces alongside comments.

Example:

```typescript
/**
 * Retrieves a product by its unique identifier.
 *
 * @param productId - Unique product identifier.
 * @returns The product details, including its name, description, and image.
 * @throws An error if the request fails or the product is unavailable.
 */
async function getProductById(productId: string): Promise<Product> {
  // Implementation
}
```

Do not document behavior that the implementation does not actually provide.

## 3. Reusable UI Components

* Build reusable components for UI patterns that appear in multiple places.
* Before creating a component, check whether an existing component can be reused or extended.
* Keep components focused on a single responsibility.
* Separate reusable presentation components from page-specific business logic when appropriate.
* Avoid duplicating markup, styling, validation, and interaction logic.
* Use consistent naming, styling, and component interfaces.

Examples of reusable components to consider:

* Product card and large product icon view.
* Search box with configurable behavior.
* Loading indicators and skeletons.
* Empty states and error messages.
* Confirmation dialogs and modal windows.
* Image display with loading and error handling.
* Reusable forms and input controls.
* Pagination and filtering controls.

Create components based on actual project requirements rather than building unnecessary abstractions in advance.

## 4. Image Uploads and Cloudinary

* Centralize Cloudinary integration in a dedicated service or utility module.
* Reuse the same upload implementation across all UI components that need image uploads.
* Avoid implementing separate Cloudinary upload logic in individual pages or components.
* Provide a consistent interface for uploading images and handling results.
* Handle loading states, upload failures, and returned image URLs appropriately.
* Keep Cloudinary configuration in environment variables or the project's established configuration mechanism.
* Never expose secret API keys or private credentials in frontend code.
* Reuse existing image display and upload components whenever possible.

## 5. Project Organization

* Keep files grouped by functional domain and responsibility.
* Follow the existing directory structure unless there is a clear reason to improve it.
* Place shared components in a common components directory.
* Place API functions in domain-organized API modules.
* Place shared business logic in reusable services or utilities.
* Keep types and interfaces organized and reusable.
* Avoid creating excessively large files that combine unrelated responsibilities.
* Avoid creating unnecessary files for trivial functionality.

Before introducing a new directory, service, component, or abstraction, determine whether an existing location or implementation is appropriate.

## 6. Working with the Agent

For every development task:

1. Inspect the relevant existing code before making changes.
2. Identify reusable APIs, components, services, and types.
3. Determine whether existing functionality should be enhanced.
4. For significant changes, present a concise implementation plan before coding.
5. Implement only the requested functionality.
6. Update existing implementations rather than introducing duplicates.
7. Check for unintended effects on existing functionality.
8. Summarize the changes and validation results briefly.

For small, straightforward changes, proceed directly without unnecessary planning.

If an architectural decision is unclear or a change could break existing functionality, explain the issue before proceeding.

## 7. API and UI Consistency

* Ensure all UI components use the appropriate shared API functions.
* Avoid making duplicate backend requests when existing data or functionality can be reused appropriately.
* Keep request and response types consistent across the frontend and backend.
* Avoid duplicating business rules between multiple UI components.
* Handle loading, success, empty, and error states consistently.
* Preserve existing API contracts unless a change is necessary and its impact is understood.
* When modifying an API, identify and update its existing consumers as needed.

## 8. Quality and Maintainability

* Prefer simple, explicit solutions over unnecessary abstractions.
* Follow the project's existing coding style and naming conventions.
* Remove duplicated logic when doing so is within the task's scope and can be done safely.
* Do not introduce new dependencies without a clear justification.
* Do not silently replace existing functionality with a different implementation.
* Do not refactor unrelated code merely because an alternative implementation seems preferable.

## 9. Definition of Done

A task is complete when:

* The requested functionality is implemented.
* Existing reusable code has been considered and reused where appropriate.
* No unnecessary duplicate APIs or components have been introduced.
* API inputs and outputs are documented.
* Existing functionality remains intact.
* Relevant validation checks have been performed, with any limitations reported.
* The implementation follows the project's organizational conventions.
