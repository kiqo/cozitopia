# Mermaid is rendered at sync time

Diagrams in Docs are Mermaid code blocks, not image files, to keep the repository small and diffable. The sync renders each block to SVG with mermaid-cli and stores it in the `doc_assets` table next to the Doc, so the same home membership check protects it, and the app shows the SVG. Rendering in the app was rejected because Compose has no Mermaid renderer, so it needs a JS bridge on the web and a WebView on Android.
