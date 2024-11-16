
import logging
from reactpy import component, html, use_location
from reactpy.testing import DisplayFixture
from reactpy_router import route, simple


log = logging.getLogger(__name__)


async def test_nested_router(display: DisplayFixture):


    def make_location_check(path, *routes):
        """Build a test route for the given path with a check_location() component hanging off it"""

        name = path.lstrip("/").replace("/", "-")


        @component
        def check_location():
            log.info("5. check_location('%s')", name)
            assert use_location().pathname == path
            return html.h1({"id": name}, path)

        return route(path, check_location(), *routes)


    @component
    def nested_component_with_routes():
        log.info("3. nested_component_with_routes()")
        return html.div(
            html.h2("Nested Component"),
            simple.router(
                make_location_check("/x"),
                make_location_check("/y"),
                make_location_check("/z"),
            )
        )


    @component
    def sample():
        log.info("2. simple()")
        return simple.router(
            html.h2("Root Component"),
            nested_component_with_routes(),
            make_location_check("/a"),
            make_location_check("/b"),
            make_location_check("/c"),
        )

    # Dsplay the sample component

    log.info("1. test_nested_router()")

    await display.show(sample)

    # Goto the test routes and confirm the associated check_location()
    # rendered

    for path, selector in [
        ("/a", "#a"),
        ("/b", "#b"),
        ("/c", "#c"),
        ("/x", "#x"),
    ]:
        log.info("4. *********** display.goto(%s) **************", path)
        await display.goto(path)
        await display.page.wait_for_selector(selector)
        # log.info('Show route path=%s', path)

    # Invode a missing route, confirm no html is displayed

    await display.goto("/missing")

    try:
        root_element = await display.root_element()
    except AttributeError:
        root_element = await display.page.wait_for_selector(
            f"#display-{display._next_view_id}", state="attached"  # type: ignore
        )

    result = await root_element.inner_text()
    assert result == 'Root Component\nNested Component'
