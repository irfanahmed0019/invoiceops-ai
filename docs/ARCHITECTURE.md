# Extraction pipeline

![InvoiceOps pipeline](assets/invoiceops-architecture.png)

The diagram above is the short version. The Mermaid source below shows the same flow in more detail.

```mermaid
flowchart TD
    A[PDF multipart upload] --> B[Extension, 10 MB, PDF signature checks]
    B --> C[Temporary PDF file]
    C --> D[PyMuPDF page text]
    D --> E[RapidOCR for pages without native text]
    E --> F[Group pages by invoice headers]
    F --> G[Default Sarvam API or optional local Qwen model]
    G --> H[Strict JSON parser and Pydantic schema]
    H --> I[Find evidence quotes in original page text]
    I --> J[Status, evidence, numeric and exact-total checks]
    J --> K[JSON fields, page references, validation errors, unassigned pages]
    K --> L[Remove temporary PDF]
```

The local model uses a manually started loopback-only llama.cpp server. It does not download a model
or fall back to a cloud provider. Sarvam remains the default. A successful HTTP response can still
contain validation errors that need review. Warnings do not automatically correct model values.
Logging records processing stages, sizes and issue counts. It never records document contents, invoice values or the uploaded file name.
