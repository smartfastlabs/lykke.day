"""Base repository implementation."""

from dataclasses import replace
from typing import Any, ClassVar, Generic, TypeVar
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.sql import Select

from lykke.core.exceptions import BadRequestError, NotFoundError
from lykke.domain import value_objects
from lykke.domain.entities.base import BaseEntityObject
from lykke.infrastructure.database.transaction import open_connection
from lykke.infrastructure.repositories.base.utils import (
    ensure_datetimes_utc,
    filter_init_false_fields,
    normalize_list_fields,
)

ObjectType = TypeVar("ObjectType", bound=BaseEntityObject)
QueryType = TypeVar("QueryType", bound=value_objects.BaseQuery)


class BaseRepository(Generic[ObjectType, QueryType]):
    """Base repository with all CRUD operations using async SQLAlchemy Core.

    Type parameters:
        ObjectType: The entity type this repository manages
        QueryType: The query type for filtering/searching (must be a subclass of BaseQuery)

    Class Attributes:
        Object: The entity class this repository manages.
        table: The SQLAlchemy table for this entity.
        QueryClass: The query class for filtering.
        excluded_row_fields: Set of field names to exclude when converting row to entity.
            Useful for database-only fields like computed date columns.
    """

    Object: type[ObjectType]
    table: "Table"  # type: ignore[name-defined]  # noqa: F821
    QueryClass: type[QueryType]

    # Fields to exclude when converting database row to entity
    # Override in subclasses for entity-specific exclusions (e.g., {"date"} for computed fields)
    excluded_row_fields: ClassVar[set[str]] = set()

    @classmethod
    def row_to_entity(cls, row: dict[str, Any]) -> ObjectType:
        """Convert a database row dict to an entity.

        Default implementation that:
        1. Filters out fields listed in `excluded_row_fields`
        2. Normalizes None values to [] for list-typed fields
        3. Constructs entity from dict using dataclass initialization

        Override this method in subclasses that need custom deserialization
        logic (e.g., handling JSON fields that need special parsing).

        Args:
            row: Dictionary containing database row data.

        Returns:
            An instance of the entity class.
        """
        # Filter out excluded fields (e.g., database-only computed columns)
        if cls.excluded_row_fields:
            data = {k: v for k, v in row.items() if k not in cls.excluded_row_fields}
        else:
            data = dict(row)

        # Normalize None values to [] for list-typed fields
        data = normalize_list_fields(data, cls.Object)

        # Normalize datetimes to UTC to avoid naive values propagating
        data = ensure_datetimes_utc(data)

        # Filter out fields with init=False (e.g., _domain_events)
        data = filter_init_false_fields(data, cls.Object)

        return cls.Object(**data)

    def _strip_pagination(self, query: QueryType) -> QueryType:
        """Return a copy of the query with pagination removed."""
        return replace(query, limit=None, offset=None)

    # Joins the unit of work that is running, if there is one.
    _get_connection = staticmethod(open_connection)

    async def get(self, key: UUID) -> ObjectType:
        """Get an object by id."""
        async with self._get_connection(for_write=False) as conn:
            stmt = select(self.table).where(self.table.c.id == key)

            result = await conn.execute(stmt)
            row = result.mappings().first()

            if row is None:
                raise NotFoundError(f"{self.Object.__name__} with id {key} not found")

            return type(self).row_to_entity(dict(row))

    def build_query(self, query: QueryType) -> Select[tuple]:
        """Build a SQLAlchemy Core select statement from a query object.

        Subclasses can override this to add custom filtering logic.
        """
        stmt: Select[tuple] = select(self.table)

        if query.limit is not None:
            stmt = stmt.limit(query.limit)

        if query.offset:
            stmt = stmt.offset(query.offset)

        # Handle date filtering if table has created_at column
        if hasattr(self.table.c, "created_at"):
            if query.created_before:
                stmt = stmt.where(self.table.c.created_at < query.created_before)

            if query.created_after:
                stmt = stmt.where(self.table.c.created_at > query.created_after)

        # Handle ordering
        if query.order_by:
            col = getattr(self.table.c, query.order_by, None)
            if col is not None:
                if query.order_by_desc:
                    stmt = stmt.order_by(col.desc())
                else:
                    stmt = stmt.order_by(col)
        else:
            # Default ordering by id
            stmt = stmt.order_by(self.table.c.id)

        return stmt

    async def search_one(self, query: QueryType) -> ObjectType:
        """Get a single object matching the query. Raises NotFoundError if none found."""
        query.limit = None  # Ensure we get all results, then take first

        async with self._get_connection(for_write=False) as conn:
            stmt = self.build_query(query)
            result = await conn.execute(stmt)
            row = result.mappings().first()

            if row is None:
                raise NotFoundError(
                    f"No results found for the given query in `{self.Object.__name__}`."
                )

            return type(self).row_to_entity(dict(row))

    async def search_one_or_none(self, query: QueryType) -> ObjectType | None:
        """Get a single object matching the query, or None if not found."""
        query.limit = None  # Ensure we get all results, then take first

        async with self._get_connection(for_write=False) as conn:
            stmt = self.build_query(query)
            result = await conn.execute(stmt)
            row = result.mappings().first()

            if row is None:
                return None

            return type(self).row_to_entity(dict(row))

    async def get_one(self, query: QueryType) -> ObjectType:
        """Backward-compatible alias for search_one."""
        return await self.search_one(query)

    async def get_one_or_none(self, query: QueryType) -> ObjectType | None:
        """Backward-compatible alias for search_one_or_none."""
        return await self.search_one_or_none(query)

    async def search(self, query: QueryType) -> list[ObjectType]:
        """Search for objects based on the provided query object."""
        async with self._get_connection(for_write=False) as conn:
            stmt = self.build_query(query)
            result = await conn.execute(stmt)
            rows = result.mappings().all()

            return [type(self).row_to_entity(dict(row)) for row in rows]

    async def paged_search(
        self, query: QueryType
    ) -> value_objects.PagedQueryResponse[ObjectType]:
        """Search for objects with pagination metadata."""
        items = await self.search(self._strip_pagination(query))
        limit = query.limit or 50
        offset = query.offset or 0
        start = offset
        end = start + limit
        total = len(items)
        paginated_items = items[start:end]

        return value_objects.PagedQueryResponse(
            items=paginated_items,
            total=total,
            limit=limit,
            offset=offset,
            has_next=end < total,
            has_previous=start > 0,
        )

    async def all(self) -> list[ObjectType]:
        """Get all objects."""
        async with self._get_connection(for_write=False) as conn:
            stmt = select(self.table)

            result = await conn.execute(stmt)
            rows = result.mappings().all()

            return [type(self).row_to_entity(dict(row)) for row in rows]

    async def put(self, obj: ObjectType) -> ObjectType:
        """Save or update an object."""
        # Prepare entity and row for save
        row = type(self).entity_to_row(obj)  # type: ignore[attr-defined]

        async with self._get_connection(for_write=True) as conn:
            insert_stmt = insert(self.table).values(**row)
            # Exclude only id from update
            update_dict = {k: v for k, v in row.items() if k != "id"}
            index_elements = ["id"]
            upsert_stmt = insert_stmt.on_conflict_do_update(
                index_elements=index_elements,
                set_=update_dict,
            )
            await conn.execute(upsert_stmt)

        return obj

    async def insert(self, obj: ObjectType) -> ObjectType:
        """Insert an object, raising if it already exists.

        This is the strict counterpart to `put()`, which is implemented as an upsert.
        """
        row = type(self).entity_to_row(obj)  # type: ignore[attr-defined]

        async with self._get_connection(for_write=True) as conn:
            insert_stmt = (
                insert(self.table)
                .values(**row)
                .on_conflict_do_nothing(index_elements=["id"])
                .returning(self.table.c.id)
            )
            result = await conn.execute(insert_stmt)
            inserted_id = result.scalar_one_or_none()
            if inserted_id is None:
                raise BadRequestError(
                    f"{self.Object.__name__} with id {obj.id} already exists"
                )

        return obj

    async def insert_many(self, *objs: ObjectType) -> list[ObjectType]:
        """Insert multiple objects in a single transaction.

        Note: For better performance, consider batching large numbers of objects.
        """
        if not objs:
            return []

        rows = [type(self).entity_to_row(obj) for obj in objs]  # type: ignore[attr-defined]

        async with self._get_connection(for_write=True) as conn:
            # Insert all rows
            for row in rows:
                insert_stmt = insert(self.table).values(**row)
                await conn.execute(insert_stmt)

        # Return the objects (they should now have persisted data)
        return list(objs)

    async def apply_updates(
        self,
        key: UUID,
        **updates: Any,
    ) -> ObjectType:
        """Apply partial updates to an object identified by id.


        Args:
            key: The id of the object to update
            **updates: Dictionary of field updates to apply

        Returns:
            The updated object
        """
        if not updates:
            # No updates to apply, just fetch and return
            return await self.get(key)

        async with self._get_connection(for_write=True) as conn:
            # Build update statement with user scope
            stmt = self.table.update().values(**updates).where(self.table.c.id == key)

            # Execute update
            await conn.execute(stmt)

        # Fetch and return updated object
        return await self.get(key)

    async def delete_many(self, query: QueryType) -> None:
        """Delete objects based on the provided query.

        User scoping is automatically applied via build_query.
        """
        await self.bulk_delete(query)

    async def bulk_delete(self, query: QueryType) -> None:
        """Delete all objects matching the query, ignoring pagination."""
        query_without_paging = self._strip_pagination(query)

        async with self._get_connection(for_write=True) as conn:
            select_stmt = self.build_query(query_without_paging)
            where_clause = getattr(select_stmt, "whereclause", None)

            stmt = delete(self.table)
            if where_clause is not None:
                stmt = stmt.where(where_clause)

            await conn.execute(stmt)

    async def delete_one(self, query: QueryType) -> None:
        """Delete a single object matching the query. Raises Exception if multiple match."""
        # First, get the object to ensure exactly one matches
        obj = await self.search_one(query)

        # Then delete it by key
        await self.delete(obj)

    async def delete(self, key: UUID | ObjectType) -> None:
        """Delete an object by id or by object."""
        # Handle both key (UUID) and object deletion
        obj_id = key if isinstance(key, UUID) else key.id

        async with self._get_connection(for_write=True) as conn:
            stmt = (
                delete(self.table)
                .where(self.table.c.id == obj_id)
                .returning(self.table.c.id)
            )
            result = await conn.execute(stmt)
            deleted_id = result.scalar_one_or_none()
            if deleted_id is None:
                raise NotFoundError(
                    f"{self.Object.__name__} with id {obj_id} not found"
                )
