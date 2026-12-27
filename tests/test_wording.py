from __future__ import annotations

from polish_law_toolkit.db.node_history import status_of
from polish_law_toolkit.wording import same_wording, wording_key


def test_a_full_stop_after_uchylony_does_not_make_a_new_wording():
    assert same_wording("(uchylony).", "(uchylony)")
    assert same_wording("(uchylony);", "(uchylony).")
    assert same_wording("3) (uchylona),", "3) (uchylona)")


def test_spacing_and_a_soft_hyphen_do_not_make_a_new_wording():
    assert same_wording("organ po\u00addatkowy  może", "organ podatkowy może")


def test_a_changed_word_is_still_a_new_wording():
    assert not same_wording("organ podatkowy", "organ celny")
    assert not same_wording("(uchylony)", "(uchylony) i nowe zdanie.")


def test_the_key_is_only_letters_and_digits():
    assert wording_key("celno--skarbowy 23 %.") == wording_key("celno-skarbowy 23%") == "celnoskarbowy23"


def test_a_provision_repealed_in_both_texts_is_unchanged_whatever_the_list_punctuation():
    assert status_of("kept", 1, "(uchylony).", "(uchylony)") == "bez_zmian"
    assert status_of("kept", 1, "(uchylony).", "inne brzmienie") == "zmienione_brzmienie"
