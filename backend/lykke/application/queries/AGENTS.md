# Application Queries Rules

Queries handle read operations that do not change system state. They use read-only repositories created from `ReadOnlyRepositoryFactory` and wired through `BaseHandler`.

---

## Mandatory: Typed Repository Declarations (mypy)

For every read-only repository a query handler uses, declare a class attribute with the exact repository protocol type.

This is **required** for both:
- runtime wiring by `BaseHandler`, and
- static safety with mypy.

If you call `self.task_ro_repo` without declaring:
`task_ro_repo: TaskRepositoryReadOnlyProtocol`,
the dependency may not be wired and mypy will not protect you.

```python
class GetDayContextHandler(BaseQueryHandler[GetDayContextQuery, DayContext]):
    task_ro_repo: TaskRepositoryReadOnlyProtocol
    day_ro_repo: DayRepositoryReadOnlyProtocol
    calendar_entry_ro_repo: CalendarEntryRepositoryReadOnlyProtocol
```

---

## Query Structure

Queries follow a pattern with a `Query` dataclass and handler class extending `BaseQueryHandler`:

```python
from dataclasses import dataclass
from datetime import date

from lykke.application.handler_factory_protocols import ReadOnlyRepositoryFactoryProtocol
from lykke.application.queries.base import BaseQueryHandler, Query
from lykke.domain.entities import UserEntity
from lykke.domain import value_objects


@dataclass(frozen=True)
class GetDayContextQuery(Query):
    """Query to get the complete context for a day."""

    date: date


class GetDayContextHandler(BaseQueryHandler[GetDayContextQuery, value_objects.DayContext]):
    """Gets the complete context for a day."""

    task_ro_repo: TaskRepositoryReadOnlyProtocol
    day_ro_repo: DayRepositoryReadOnlyProtocol

    async def handle(
        self, query: GetDayContextQuery
    ) -> value_objects.DayContext:
        tasks = await self.task_ro_repo.search(
            value_objects.TaskQuery(date=query.date)
        )
        # self.user is always available on BaseHandler
        day_id = DayEntity.id_from_date_and_user(query.date, self.user.id)
        day = await self.day_ro_repo.get(day_id)
        return value_objects.DayContext(day=day, tasks=tasks)
```

---

## Key Rules for Queries

1. **Extend BaseQueryHandler** - Use `BaseQueryHandler[QueryT, ResultT]` base class
2. **Define Query dataclass** - Use frozen dataclass (usually extending `Query`) for query parameters
3. **Implement handle()** - Implement async `handle(query: QueryType) -> ResultType`
4. **Declare typed repos first** - Every `self.*_ro_repo` usage must have a mypy protocol annotation on the handler class
5. **Use ReadOnlyRepositories** - Queries should use `self.*_ro_repo` dependencies; no writes
6. **No mutations** - Queries must not modify state
7. **No `uow.add()`** - Queries don't track entities for persistence
8. **Return a single typed result** - Return a domain entity, a value object, a list of either, or a **result dataclass**. Do not return tuples or dicts; for multiple values use a frozen dataclass (e.g. `GetIncrementalChangesResult(changes=..., last_timestamp=...)`).
9. **Use query objects** - Use value objects like `TaskQuery` for filtering
10. **Side-effect free** - Queries should not trigger side effects

---

## Result Type (handle return value)

**Query handlers must return a single typed value.** Use one of:

- A **domain entity** (e.g. `TaskEntity`, `DayEntity`)
- A **value object** from domain (e.g. `DayContext`, `TaskQuery`)
- A **list** of either (e.g. `list[TaskEntity]`)
- A **result dataclass** when the result has multiple fields (e.g. `GetIncrementalChangesResult(changes=[], last_timestamp=None)`)

Define result dataclasses in the same module as the handler, frozen and with clear field names. `list[SomeEntity]` is fine, since it says exactly what is in it. Do **not** return a `tuple`, a `dict`, or a list that is untyped or holds those.

---

## Read-Only Repositories

Queries use read-only repositories wired by `BaseHandler` from `ReadOnlyRepositories` protocol annotations:

```python
class GetDayContextHandler(BaseQueryHandler[GetDayContextQuery, DayContext]):
    # Type annotation tells BaseHandler what to wire
    task_ro_repo: TaskRepositoryReadOnlyProtocol

    async def handle(self, query: GetDayContextQuery) -> DayContext:
        tasks = await self.task_ro_repo.search(TaskQuery(date=query.date))
        return DayContext(day=day, tasks=tasks)
```

**Available ro_repo properties** (from BaseHandler):
- `self.task_ro_repo`
- `self.day_ro_repo`
- `self.day_template_ro_repo`
- `self.routine_ro_repo`
- `self.calendar_entry_ro_repo`
- And all other repositories defined in `application/unit_of_work.py:ReadOnlyRepositories`

---

## Gotchas

### 1. Queries Must Use Read-Only Repositories

**Issue:** Queries should use read-only repositories from `BaseQueryHandler`, not a Unit of Work.

```python
# Wrong - using UoW for reads
async with self._uow_factory.create(self.user) as uow:
    tasks = await uow.task_ro_repo.search(query)

# Right - using ro_repo properties
tasks = await self.task_ro_repo.search(query)
```

### 2. Read-Only Repositories Are Not Transactional

**Issue:** Read-only repositories don't participate in transactions. Each repository call may use its own connection.

```python
# Each call may see different database state
tasks = await self.task_ro_repo.search(query1)
days = await self.day_ro_repo.search(query2)
# These may see different database states if called between commits
```

### 3. Missing Type Annotation = Missing Dependency

**Issue:** BaseHandler dependency wiring depends on typed class annotations.

```python
# Wrong - no declaration, not mypy-safe
class BadHandler(BaseQueryHandler[Q, R]):
    async def handle(self, query: Q) -> R:
        return await self.task_ro_repo.get(query.task_id)

# Right - explicit protocol type
class GoodHandler(BaseQueryHandler[Q, R]):
    task_ro_repo: TaskRepositoryReadOnlyProtocol

    async def handle(self, query: Q) -> R:
        return await self.task_ro_repo.get(query.task_id)
```

### 4. Do Not Add Pass-Through `__init__`

**Issue:** A constructor that only forwards args to `super().__init__()` adds noise and should be removed.

```python
# Wrong - pass-through only
class NoisyHandler(BaseQueryHandler[Q, R]):
    def __init__(
        self,
        *,
        user: UserEntity,
        repository_factory: ReadOnlyRepositoryFactoryProtocol,
    ) -> None:
        super().__init__(user=user, repository_factory=repository_factory)

# Right - no __init__ unless you have extra setup
class CleanHandler(BaseQueryHandler[Q, R]):
    task_ro_repo: TaskRepositoryReadOnlyProtocol
```

Keep `__init__` only when you add handler-specific dependencies or setup logic.

### 5. Use Repository Search Methods

**Issue:** Repositories provide multiple search methods for different use cases.

```python
# Get single entity by ID (raises NotFoundError if not found)
task = await self.task_ro_repo.get(task_id)

# Search with query object (returns list)
tasks = await self.task_ro_repo.search(TaskQuery(date=date))

# Search for one or raise (NotFoundError if not found)
task = await self.task_ro_repo.search_one(TaskQuery(date=date))

# Search for one or None
task = await self.task_ro_repo.search_one_or_none(TaskQuery(date=date))

# Get all entities
all_tasks = await self.task_ro_repo.all()

# Paged search with metadata
result = await self.task_ro_repo.paged_search(TaskQuery(limit=10, offset=0))
# result.items, result.total, result.has_next, result.has_previous
```

---

## Testing Guidance

### Unit Testing Queries

Test query handlers with mocked read-only repositories:

```python
@pytest.mark.asyncio
async def test_get_day_context(mock_ro_repo_factory, test_user):
    """Test get_day_context query."""
    handler = GetDayContextHandler(
        user=test_user,
        repository_factory=mock_ro_repo_factory,
    )

    # Handler creates repos via factory.create(user)
    allow(mock_ro_repo_factory).create(test_user).and_return(mock_ro_repos)
    allow(mock_ro_repos.task_ro_repo).search(...).and_return([task1, task2])
    allow(mock_ro_repos.day_ro_repo).get(...).and_return(day)

    query = GetDayContextQuery(date=date(2025, 1, 1))
    result = await handler.handle(query)

    assert len(result.tasks) == 2
    assert result.day == day
```

### Test Location

Query handler tests go in:

- `tests/unit/application/queries/` - Query handler tests
- Use `dobles` for mocking protocols
- Mock all dependencies (repositories)

### Test Patterns

1. **Mock protocols** - Use `dobles` to mock protocol methods
2. **Test business logic** - Verify handlers orchestrate correctly
3. **Test error cases** - Verify error handling
4. **Test side-effect free** - Verify queries don't modify state

---

## Common Patterns

### Query Handler Pattern

```python
@dataclass(frozen=True)
class MyQuery(Query):
    filter_value: str
    limit: int | None = None


class MyQueryHandler(BaseQueryHandler[MyQuery, list[Entity]]):
    entity_ro_repo: MyEntityRepositoryReadOnlyProtocol

    async def handle(self, query: MyQuery) -> list[Entity]:
        entities = await self.entity_ro_repo.search(
            EntityQuery(filter_value=query.filter_value, limit=query.limit)
        )

        return sorted(entities, key=lambda e: e.created_at)
```

### Query with Aggregation

```python
class GetDayContextHandler(BaseQueryHandler[GetDayContextQuery, DayContext]):
    day_ro_repo: DayRepositoryReadOnlyProtocol
    task_ro_repo: TaskRepositoryReadOnlyProtocol
    calendar_entry_ro_repo: CalendarEntryRepositoryReadOnlyProtocol

    async def handle(self, query: GetDayContextQuery) -> DayContext:
        # Fetch multiple related entities
        day, tasks, calendar_entries = await asyncio.gather(
            self.day_ro_repo.get(day_id),
            self.task_ro_repo.search(TaskQuery(date=query.date)),
            self.calendar_entry_ro_repo.search(CalendarEntryQuery(date=query.date)),
        )
        
        return DayContext(
            day=day,
            tasks=tasks,
            calendar_entries=calendar_entries,
        )
```

### Query with Computed Results

```python
class PreviewDayHandler(BaseQueryHandler[PreviewDayQuery, DayContext]):
    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol
    routine_ro_repo: RoutineRepositoryReadOnlyProtocol

    async def handle(self, query: PreviewDayQuery) -> DayContext:
        # Fetch template and routines
        template = await self.day_template_ro_repo.get(query.template_id)
        routines = await self.routine_ro_repo.all()
        
        # Compute what tasks would be created (but don't create them)
        preview_tasks = self._compute_tasks_from_routines(
            routines, template, query.date
        )
        
        return DayContext(
            day=DayEntity.create_for_date(query.date, template=template),
            tasks=preview_tasks,
        )
```
