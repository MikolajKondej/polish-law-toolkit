"""The text the reader left out, and the citations it had to break.

The pages under `/pominiete` and `/cytaty`: what each skipped line was and why,
the PDF open on it, and the approval of a pattern of them.  They were once part
of `review.py` and share its vocabulary (`RULE_LABELS`, the fingerprints), which
is why they import from it rather than repeat it.
"""

from __future__ import annotations

from urllib.parse import urlencode

from fastapi import APIRouter, Form, Request
from fastapi import HTTPException
from fastapi.responses import HTMLResponse, RedirectResponse, Response

from ..deps import Deps
from ..navigation import act_or_404, nav, viewing
from ...pdf.highlight import annotate_omitted, colour_of
from ..rendering import eksport
from .corrections import ROLE_LABELS
from .files import saved_pdf


#: The rules that set a line aside (K1.3b), as the view names them.
from .review import RULE_LABELS, _by_rule, _patterns, g_rule, omitted_lines, pattern_fingerprint


def router(deps: Deps) -> APIRouter:
    settings = deps.settings
    templates = deps.templates
    get_db = deps.get_db
    router = APIRouter()

    @router.get("/act/{publisher}/{year}/{position}/pominiete", response_class=HTMLResponse)
    def skipped_view(request: Request, publisher: str, year: int, position: int,
                     rola: str | None = None, na: str | None = None,
                     wydanie: str | None = None):
        """What the import read and did not put into a provision, grouped by why.

        The completeness check says a number of lines went elsewhere; a number
        nobody can look at is one to take on trust.  Here every such line is
        listed under the role the parser gave it - running head, footnote, margin,
        front matter, signature, hand-skipped, nowhere - with its page and a link
        that opens the PDF on it, so 600 running heads can be passed over in one
        look and the single line that was not one stands out.
        """
        with get_db() as db:
            view = viewing(db, publisher, year, position, na, wydanie)
            text = view.text
            groups: dict[str, list] = {}
            omitted = omitted_lines(db, text["id"])
            for line in omitted:
                groups.setdefault(line["role"], []).append(line)
            # Acts imported before boxes were recorded cannot be marked in the PDF.
            unmarked = sum(1 for l in omitted if not l["page"] or l["bbox_x1"] is None)
            approved = db.approved_fingerprints(view.act["id"])
            ordered = sorted(groups.items(), key=lambda kv: (kv[0] != "orphan", -len(kv[1])))
            return templates.TemplateResponse(
                request, "pominiete.html",
                {"act": view.act, "text": text, "view": view, "nav": nav(db, view, "/pominiete", export_mode=eksport(request)),
                 "groups": [{"role": r, "label": ROLE_LABELS.get(r, r), "lines": ls,
                             "pages": sorted({l["page"] for l in ls if l["page"]}),
                             "rules": _by_rule(ls),
                             "patterns": [{**p, "fingerprint": pattern_fingerprint(g_rule(p["first"]), p["pattern"]),
                                           "approved": pattern_fingerprint(g_rule(p["first"]), p["pattern"]) in approved}
                                          for p in _patterns(ls)]}
                            for r, ls in ordered],
                 "rola": rola, "unmarked": unmarked,
                 "colours": {r: "#%02x%02x%02x" % tuple(round(c * 255) for c in colour_of(r))
                             for r, _ in ordered}},
            )

    @router.get("/act/{publisher}/{year}/{position}/pominiete/pdf")
    def skipped_pdf(publisher: str, year: int, position: int,
                    na: str | None = None, wydanie: str | None = None):
        """The version's own PDF with a box on every omitted line.

        Built from the saved copy and the stored lines, never a download.  Kept
        on disk under the hash of both, so a re-read (other lines) or a new file
        makes its own entry and an unchanged one is not rebuilt per click.
        """
        import hashlib

        with get_db() as db:
            view = viewing(db, publisher, year, position, na, wydanie)
            payload = saved_pdf(db, settings, view.act, view.text)
            if payload is None:
                raise HTTPException(
                    404, "Pliku PDF tej wersji nie ma na dysku - pobierz go jeszcze raz.")
            lines = omitted_lines(db, view.text["id"])
        key = hashlib.sha256(payload)
        for line in lines:
            key.update(repr((line["page"], line["bbox_x0"], line["bbox_y0"], line["bbox_x1"],
                             line["bbox_y1"], line["role"], line["set_aside_by"],
                             line["text"])).encode())
        cached = settings.root / "pominiete" / f"{key.hexdigest()}.pdf"
        if cached.exists():
            marked = cached.read_bytes()
        else:
            marked, _ = annotate_omitted(
                payload, lines, lambda l: ROLE_LABELS.get(l["role"], l["role"]) + " — "
                + RULE_LABELS.get(g_rule(l), g_rule(l)))
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_bytes(marked)
        name = (view.text["file_name"] or "akt.pdf").removesuffix(".pdf") + "-pominiete.pdf"
        return Response(content=marked, media_type="application/pdf", headers={
            "Content-Disposition": f'inline; filename="{name}"',
            "Cache-Control": "private, no-cache"})

    @router.post("/act/{publisher}/{year}/{position}/pominiete/zatwierdz")
    def approve_skipped(publisher: str, year: int, position: int,
                        fingerprint: str = Form(...), cofnij: str = Form(""),
                        na: str | None = Form(None), wydanie: str | None = None):
        """Settle a whole pattern of set-aside lines at once (K1.3e)."""
        with get_db() as db:
            act, _text = act_or_404(db, publisher, year, position)
            if cofnij:
                db.unapprove_diff(act["id"], fingerprint)
            else:
                db.approve_diffs(act["id"], [fingerprint], kind="pominiete",
                                 note="wzorzec pominiętych wierszy uznany za meble")
        query = urlencode({k: v for k, v in (("na", na), ("wydanie", wydanie)) if v})
        return RedirectResponse(f"/act/{publisher}/{year}/{position}/pominiete"
                                + (f"?{query}" if query else ""), status_code=303)

    @router.get("/act/{publisher}/{year}/{position}/cytaty", response_class=HTMLResponse)
    def quotations_view(request: Request, publisher: str, year: int, position: int,
                        na: str | None = None, wydanie: str | None = None):
        """Every citation that had to be broken, from its first line to its last (K10.1).

        A „…” the typesetting never closed hides every header after it, so the
        question is always the same: what stood between the opening and the
        break, and did any of it look like a provision?  Each run is shown with
        every line it covered, the headers it held back first, and the file open
        on its first line.
        """
        from ...graph import read_source_lines
        from ...parsing.markers import OwnArticleColumn
        from ...text import QuoteSpan

        with get_db() as db:
            view = viewing(db, publisher, year, position, na, wydanie)
            text = view.text
            lines = sorted(read_source_lines(db, text["id"]), key=lambda ln: ln.ordinal)
            span = QuoteSpan(OwnArticleColumn())
            inside: list = []
            runs = []
            for line in lines:
                if line.role in ("footnote", "margin", "running_head"):
                    continue
                before = len(span.healed_runs)
                span.step((line.text or "").strip(), page=line.page, x0=line.x0)
                if span.opened_before or (span.balance > 0 and not inside):
                    inside.append(line)
                if len(span.healed_runs) > before:
                    record = span.healed_runs[-1]
                    runs.append({"record": record, "lines": inside[:400],
                                 "first": inside[0] if inside else line, "broken": line})
                    inside = []
                elif span.balance == 0:
                    inside = []
            return templates.TemplateResponse(
                request, "cytaty.html",
                {"act": view.act, "text": text, "view": view, "nav": nav(db, view, "/cytaty", export_mode=eksport(request)),
                 "runs": runs, "left_open": span.left_open},
            )

    return router
