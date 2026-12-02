# Privacy notes for the MVP

- Uploads are sent to the backend only after the user presses Generate.
- The backend validates the uploaded image and forwards it to the configured image provider.
- This MVP does not store uploads or results in a database or object storage.
- Generated image data is returned to the browser as a data URL; users can download it.
- Provider processing is subject to the provider's own terms and data handling policies.
- Do not upload a person's image without their permission.
- Before public launch, publish a jurisdiction-appropriate privacy notice, document provider processing, add retention controls, rate limits and a way to report misuse.
