from typing import cast
import logging 
from reactpy import component, html, run, use_memo
from reactpy.types import VdomDict
from reactpy_router import link, route, simple

from examples.icon import Icon_Dashboard, ICON

logging.basicConfig(
    format="%(levelname)s %(asctime)s.%(msecs)03d %(module)12s/%(lineno)-5d %(message)s",
    datefmt="%H:%M:%S",
    level=logging.INFO
)

log = logging.getLogger(__name__)

@component
def SideBarItem(text:str, icon: ICON, to:str):

    log.info('SideBarItem(%s)', text)

    def to_vdom_dict(comp: ICON) -> VdomDict:
        icon_comp = comp()
        return cast(VdomDict, icon_comp.type())

    return link(
        html.div(
            to_vdom_dict(icon),
            html.span(text)
        ),
        to=to
    )


@component
def AppMain():

    @component
    def root():
        log.info('root()')
        return html.div(
            html.h2('ROOT'),
            SideBarItem("Page A", icon=Icon_Dashboard, to="/a")

        )

    @component
    def page_a():
        log.info('page_a()')
        return html.div(
            html.h2('Page A'),
            link("[Home]", to="/")
        )

    @component
    def TopBar():
        log.info('TopBar()')
        return html.h2("Router Test")


    return html.div(
        TopBar(),
        simple.router(
            route("/", root()),
            route("/a", page_a()),
        )
    )


# python -m examples.router_test
#
# Internally app is run by Uvicorn/starlette
#

if __name__ == "__main__":
    run(AppMain)
