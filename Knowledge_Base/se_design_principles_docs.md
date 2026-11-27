# Software Engineering & Design Patterns Domain Knowledge Base

## 1. SOLID Principles and Core Design Principles

### The Five SOLID Principles
SOLID is an acronym for five object-oriented design principles intended to make software architectures understandable, flexible, and maintainable:
1. Single Responsibility Principle (SRP): A class or module should have only one reason to change, meaning it should encapsulate one cohesive responsibility or actor.
2. Open/Closed Principle (OCP): Software entities should be open for extension so new behavior can be added, but closed for modification so existing tested source code remains untouched, typically achieved through polymorphism and interfaces.
3. Liskov Substitution Principle (LSP): Objects of a superclass must be replaceable with objects of their subclasses without breaking application behavior or invariants (avoiding violations like the Square-Rectangle problem).
4. Interface Segregation Principle (ISP): Clients should not be forced to depend upon fat interfaces containing methods they do not use; large interfaces should be split into smaller, role-specific interfaces.
5. Dependency Inversion Principle (DIP): High-level modules should not depend on low-level modules; both should depend on abstractions, implemented via Dependency Injection.

### Core Architecture Principles: DRY, KISS, YAGNI, and Law of Demeter
- DRY (Don't Repeat Yourself): Every piece of domain knowledge should have a single authoritative representation in the system.
- KISS (Keep It Simple, Stupid): Avoids unnecessary complexity and favors simple designs.
- YAGNI (You Aren't Gonna Need It): Warns against building speculative features before they are actually required.
- Law of Demeter (Principle of Least Knowledge): An object should only communicate with its immediate friends (itself, its fields, method parameters, or instantiated objects), avoiding train-wreck method chaining that tightly couples callers to internal object graphs.
- Cohesion and Coupling: Strive for High Cohesion (modules with strongly related responsibilities) and Low Coupling (minimal interdependence between modules).

---

## 2. Gang of Four Design Patterns: Creational and Structural

### Creational Patterns: Singleton, Factory, Builder, Prototype
- Singleton Pattern: Restricts a class to a single instance and provides a global access point using a private constructor, made thread-safe via eager initialization, Bill Pugh inner holder class, or Double-Checked Locking with a volatile variable.
- Factory Method vs Abstract Factory: Factory Method uses inheritance and subclass method overriding to instantiate a single product class, whereas Abstract Factory uses object composition to provide an interface for creating families of related or dependent product objects.
- Builder Pattern: Separates complex object construction from its representation, allowing step-by-step creation via fluent method chaining to avoid the telescoping constructor anti-pattern.
- Prototype Pattern: Creates new objects by cloning an existing prototype instance, distinguishing between shallow copies (sharing nested object references) and deep copies (recursively duplicating full object graphs).

### Structural Patterns: Adapter, Decorator, Facade, Proxy, Composite, Flyweight, Bridge
- Adapter Pattern: Acts as a structural wrapper converting an existing class's interface into another interface expected by the client.
- Decorator Pattern: Dynamically attaches additional responsibilities to an object at runtime by wrapping it in decorator classes implementing the same interface, avoiding subclass explosion.
- Facade Pattern: Provides a simplified, unified high-level interface to a complex subsystem of classes.
- Proxy Pattern: Provides a surrogate or placeholder object controlling access to a real service, used for virtual lazy loading, access protection, caching, or remote calls.
- Composite Pattern: Composes objects into tree structures representing part-whole hierarchies, allowing clients to treat individual leaves and composite containers uniformly.
- Flyweight Pattern: Minimizes memory usage for millions of objects by sharing immutable intrinsic state while passing extrinsic context-dependent state from outside.
- Bridge Pattern: Decouples an abstraction from its implementation using composition so both can vary independently, turning a Cartesian product of subclasses into orthogonal hierarchies.

---

## 3. Gang of Four Design Patterns: Behavioral

### Behavioral Patterns: Observer, Strategy, State, Command, Template Method, Chain of Responsibility, Iterator, Mediator, Visitor
- Observer Pattern (Pub-Sub): Defines a one-to-many dependency where a Subject notifies all registered Observers automatically upon state changes.
- Strategy Pattern: Encapsulates a family of interchangeable algorithms behind a common interface, letting clients swap algorithms at runtime and eliminating conditional switch statements.
- State Pattern: Similar UML structure to Strategy, but encapsulates state-specific behaviors where the Context or State objects automatically transition between states.
- Command Pattern: Encapsulates a request as an independent object, enabling operation parameterization, request queuing, and undo/redo functionality.
- Template Method Pattern: Defines an algorithm skeleton in a base class, deferring customizable steps to subclasses via hook methods.
- Chain of Responsibility: Passes requests along a pipeline of handlers where each handler decides to process, forward, or short-circuit the request.
- Iterator Pattern: Provides sequential traversal of aggregate collection elements without exposing internal representations.
- Mediator Pattern: Centralizes communication between components through a mediator object, converting a chaotic many-to-many mesh into a star topology.
- Visitor Pattern: Separates algorithms from object structures using Double Dispatch, allowing new operations without modifying element classes.

---

## 4. Architectural Styles, Clean Architecture, and Distributed Patterns

### Architectural Styles: Monolith vs Microservices, MVC, MVP, MVVM, and Hexagonal
- Monolith vs Microservices: Monoliths bundle all business logic into a single deployable unit sharing a database, while Microservices decompose systems into independently deployable services around business domains with database-per-service isolation.
- UI Architectures (MVC, MVP, MVVM): MVC updates models through controllers and views; MVP uses a passive view delegating UI logic to a presenter; MVVM binds views declaratively to observable viewmodel properties using two-way data binding.
- Hexagonal Architecture (Clean Architecture): Isolates core business domain logic at the center with zero framework dependencies, communicating with external databases and controllers via Ports (interfaces) and Adapters (implementations).

### Distributed and Enterprise Patterns
- Domain-Driven Design (DDD): Uses strategic patterns like Bounded Contexts and Ubiquitous Language, and tactical patterns like Entities, Value Objects, and Aggregate Roots.
- CQRS and Event Sourcing: CQRS separates write command models from read query models, while Event Sourcing persists state changes as an immutable append-only event log.
- Circuit Breaker Pattern: Prevents cascading failures by transitioning between Closed, Open, and Half-Open states when remote services fail.
- Strangler Fig Pattern: Incrementally migrates legacy monoliths by placing a routing proxy in front and gradually extracting features to microservices.

---

## 5. Software Development Lifecycle, Testing, and Deployment

### Development Methodologies: Waterfall vs Agile (Scrum vs Kanban)
- Waterfall: Linear sequential model where each phase must finish before the next begins.
- Agile (Scrum vs Kanban): Delivers software iteratively; Scrum uses time-boxed Sprints with fixed ceremonies, while Kanban uses continuous flow and Work-In-Progress (WIP) limits.

### Testing and TDD
- Testing Pyramid: Structures automated tests into a large base of fast Unit Tests, a middle layer of Integration Tests, and a top layer of slow End-to-End (E2E) UI tests.
- Test-Driven Development (TDD): Iterative practice following the Red-Green-Refactor cycle: write a failing test, write minimal passing code, and refactor.
- Test Doubles: Stubs return canned answers, Mocks verify interaction behaviors, and Fakes provide working lightweight implementations.

### CI/CD and Deployment Strategies
- CI/CD: Continuous Integration builds and tests code automatically on commit; Continuous Delivery ensures code is always deployable, while Continuous Deployment releases passing builds automatically.
- Blue-Green vs Canary Deployment: Blue-Green maintains two identical environments for instant traffic cutover, while Canary rolls out changes gradually to a small percentage of users.

### API Design, Technical Debt, and Versioning
- REST vs GraphQL vs gRPC: REST uses resource URIs and HTTP caching; GraphQL allows precise client-specified queries; gRPC uses HTTP/2 and Protobuf binary serialization for high-performance microservices.
- Technical Debt & Refactoring: Technical debt is the future cost of expedited design shortcuts; refactoring removes code smells without changing external behavior.
- Semantic Versioning (SemVer): Uses MAJOR.MINOR.PATCHing to communicate breaking API changes, new features, and bug fixes.