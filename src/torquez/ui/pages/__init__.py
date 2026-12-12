from __future__ import annotations

from ..page import Page


def build_pages(ctx) -> list[Page]:
    from .engine_page import EnginePage
    pages: list[Page] = []
    import importlib
    for mod, cls in (("overview_page", "OverviewPage"), (None, None), ("transmission_page", "TransmissionPage"),
                     ("driveline_page", "DrivelinePage"), ("body_page", "BodyPage"),
                     ("suspension_page", "SuspensionPage"), ("brakes_page", "BrakesPage"),
                     ("steering_page", "SteeringPage"), ("tyres_page", "TyresPage"),
                     ("performance_page", "PerformancePage"), ("garage_page", "GaragePage")):
        if mod is None:
            pages.append(EnginePage(ctx))
            continue
        try:
            m = importlib.import_module(f"{__name__}.{mod}")
            pages.append(getattr(m, cls)(ctx))
        except ModuleNotFoundError:
            p = Page(ctx)
            pages.append(p)
    return pages
