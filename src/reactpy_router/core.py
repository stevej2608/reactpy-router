"""Core functionality for the reactpy-router package."""

from __future__ import annotations
import logging

from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Iterator, Sequence, TypeVar, List
from urllib.parse import parse_qs

from reactpy import (
    component,
    create_context,
    event,
    html,
    use_context,
    use_location,
    use_memo,
    use_state,
)
from reactpy.backend.hooks import ConnectionContext, use_connection
from reactpy.backend.types import Connection, Location
from reactpy.core.types import VdomChild, VdomDict
from reactpy.core.component import Component
from reactpy.types import ComponentType, Context
from reactpy.web.module import export, module_from_file

from reactpy_router.types import Route, RouteCompiler, Router, RouteResolver

log = logging.getLogger(__name__)

R = TypeVar("R", bound=Route)


def route(path: str, element: Any | None, *routes: Route) -> Route:
    """Create a route with the given path, element, and child routes"""
    return Route(path, element, routes)


def create_router(compiler: RouteCompiler[R]) -> Router[R]:
    """A decorator that turns a route compiler into a router"""

    @component
    def _nested(routes:List[R], components: List[Component]):
        return html._(
            router_component(*routes, compiler=compiler),
            html._(*components)
        )

    def wrapper(*routes: R | Component | VdomDict) -> ComponentType:

        log.info("create_router.wrapper()")

        _components = [c for c in routes if not isinstance(c, Route)]
        _routes = [r for r in routes if isinstance(r, Route)]

        if not _components:
            return router_component(*_routes, compiler=compiler)
        else:
            return _nested(routes=_routes, components=_components)

    log.info("create_router()")

    return wrapper


@component
def router_component(
    *routes: R,
    compiler: RouteCompiler[R],
) -> VdomDict | None:
    """A component that renders the first matching route using the given path compiler"""

    old_conn = use_connection()
    location, set_location = use_state(old_conn.location)

    log.info('router_component() location=%s, routes=[%s]', old_conn.location, routes[0].path)

    resolvers = use_memo(
        lambda: tuple(map(compiler, _iter_routes(routes))),
        dependencies=(compiler, hash(routes)),
    )

    # Itterate over all compiled route resolvers to find a match for
    # the incomming location

    match = use_memo(lambda: _match_route(resolvers, location))

    def _on_change(event):
        log.info('_history.on_change')
        set_location(Location(**event))

    if match is not None:

        # We have route match. The match contains the reactpy
        # component to be called and the resolved parameters

        element, params = match
        return html._(
            ConnectionContext(
                _route_state_context(
                    element,
                    value=_RouteState(set_location, params)
                    ),
                value=Connection(old_conn.scope, location, old_conn.carrier),
            ),
            _history({"on_change": _on_change}),
        )

    return None


@component
def link(*children: VdomChild, to: str, **attributes: Any) -> VdomDict:
    """A component that renders a link to the given path"""
    set_location = _use_route_state().set_location

    @event
    def on_click(event):
        log.info('on_click')
        set_location(Location(**event))

    attrs = {
        **attributes,
        "to": to,
        "onClick": on_click,
    }
    return _link(attrs, *children)

@component
def Navigate(to: str, **attributes: Any) -> VdomDict:
    """A component pushes window.history"""

    set_location = _use_route_state().set_location

    @event
    def on_click(event):
        set_location(Location(**event))

    attrs = {
        **attributes,
        "to": to,
        "onClick": on_click,
    }
    return _navigate(attrs)


def use_params() -> dict[str, Any]:
    """Get parameters from the currently matching route pattern"""
    return _use_route_state().params


def use_query(
    keep_blank_values: bool = False,
    strict_parsing: bool = False,
    errors: str = "replace",
    max_num_fields: int | None = None,
    separator: str = "&",
) -> dict[str, list[str]]:
    """See :func:`urllib.parse.parse_qs` for parameter info."""
    return parse_qs(
        use_location().search[1:],
        keep_blank_values=keep_blank_values,
        strict_parsing=strict_parsing,
        errors=errors,
        max_num_fields=max_num_fields,
        separator=separator,
    )


def _iter_routes(routes: Sequence[R]) -> Iterator[R]:
    for parent in routes:
        for child in _iter_routes(parent.routes):
            yield replace(child, path=parent.path + child.path)  # type: ignore[misc]
        yield parent


def _match_route(
    compiled_routes: Sequence[RouteResolver], location: Location
) -> tuple[Any, dict[str, Any]] | None:
    """Itterate over all compiled route resolvers, return the first match"""
    for resolver in compiled_routes:
        match = resolver.resolve(location.pathname)
        if match is not None:
            return match
    return None


_link, _history, _navigate = export(
    module_from_file("reactpy-router", file=Path(__file__).parent / "bundle.js"),
    ("Link", "History", "Navigate"),
)


@dataclass
class _RouteState:
    set_location: Callable[[Location], None]
    params: dict[str, Any]


def _use_route_state() -> _RouteState:
    route_state = use_context(_route_state_context)
    assert route_state is not None
    return route_state


_route_state_context: Context[_RouteState | None] = create_context(None)
