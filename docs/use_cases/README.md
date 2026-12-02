# Use Cases Specification

## Overview

This directory contains detailed specifications for all 5 core use cases of
the Mobile Ordering System. Each use case is documented with its business
logic, actors, pre/post conditions, and workflow diagrams.

## Use Cases

| ID  | Name                | Description                                                        | Status      |
| --- | ------------------- | ------------------------------------------------------------------ | ----------- |
| UC1 | Customize Item      | Customer customizes menu items with modifiers before ordering      | ✅ Complete |
| UC2 | Checkout & Shipping | Customer completes checkout and provides shipping information      | ✅ Complete |
| UC3 | Merchant Processing | Merchant receives and processes incoming orders                    | ✅ Complete |
| UC4 | Automated Dispatch  | System automatically assigns delivery partners to orders           | ✅ Complete |
| UC5 | Tracking & Reorder  | Customer tracks order status and reorders previously ordered items | ✅ Complete |

## Architecture Diagrams

- [Use Case Overview](../architecture/01_use_case_overview.puml)
- [System Architecture](../architecture/02_system_architecture.puml)
- [Entity Relationship Diagram](../architecture/03_erd_diagram.puml)

## How to View Diagrams

Each use case specification includes embedded PNG images of its Activity
and Sequence diagrams. All rendered images live in `docs/public`. To
regenerate them:

1. **Generate PNG images from PlantUML source files into `docs/public`**:

   ```bash
   java -jar plantuml.jar -tpng -o docs/public docs/architecture/*.puml
   java -jar plantuml.jar -tpng -o docs/public docs/use_cases/UC*/*.puml
   ```

2. **View the generated PNG files** in `docs/public`:
   - Architecture diagrams: `docs/public/D2C F&B Platform *.png`
   - Use case diagrams: `docs/public/UC*.png`

3. **View the Markdown specifications** which reference these PNG files.

## Documentation Standards

Each use case specification follows the standard software engineering
documentation format:

- **Description**: Business goal and purpose
- **Actors**: Primary and secondary actors involved
- **Preconditions**: System state before the use case starts
- **Postconditions**: System state after the use case completes
- **Basic Flow**: Normal execution path
- **Alternative/Exception Flows**: Edge cases and error handling
- **Diagrams**: Activity and Sequence diagrams showing the workflow

## Related Documentation

- [System Architecture](../architecture/README.md)
- [Database Schema](../architecture/README.md)
- [API Documentation](../api/README.md)
- [Frontend Documentation](../ui/README.md)
