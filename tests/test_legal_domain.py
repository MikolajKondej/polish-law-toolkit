"""Acts are sorted into fields of law from their title and the source's keywords."""

from __future__ import annotations

from starlette.datastructures import QueryParams

from polish_law_toolkit import legal_domain
from polish_law_toolkit.modules.unified.web.filtry import ActFilters


def test_a_tax_act_is_tax_law_even_when_its_keywords_wander_into_other_fields():
    fields = legal_domain.fields_of("Ustawa z dnia 11 marca 2004 r. o podatku od towarów i usług",
                                    ["rolnictwo", "transport morski"])
    assert fields == ("podatkowe",)


def test_the_keywords_decide_when_the_title_says_nothing_about_the_field():
    title = "Rozporządzenie Ministra Finansów z dnia 1 stycznia 2020 r. w sprawie wzorów"
    assert legal_domain.fields_of(title, '["ulgi podatkowe", "formularze"]') == ("podatkowe",)
    assert legal_domain.fields_of(title, None) == ()


def test_a_fee_for_an_act_is_not_mistaken_for_a_wage():
    assert "pracy" not in legal_domain.fields_of("Ustawa o opłacie skarbowej", [])


def test_the_list_keeps_only_acts_of_the_chosen_field_and_the_address_remembers_it():
    filters = ActFilters.from_params(QueryParams("dziedzina=podatkowe&dziedzina=zly"))
    assert filters.url() == "/ujednolicone?dziedzina=podatkowe"
    row = lambda title, kw: {"title": title, "keywords_json": kw, "text_id": 1, "in_force": 1,  # noqa: E731
                             "publisher": "DU", "year": 2000, "republished": 0, "waiting": 0,
                             "last_checked_at": None, "checks_open": 0}
    rows = [row("Ustawa o podatku dochodowym", "[]"), row("Kodeks karny", "[]"),
            row("Rozporządzenie w sprawie x", '["akcyza"]')]
    assert [r["title"] for r in rows if filters.matches(r)] == [
        "Ustawa o podatku dochodowym", "Rozporządzenie w sprawie x"]
    assert filters.counts(rows)["dziedzina"]["podatkowe"] == 2
