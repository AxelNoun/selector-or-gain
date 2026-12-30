import numpy as np
import pytest

from selector_or_gain.analysis import huang


def derivatives(tmp_path):
    table = (
        "Subject,LOR time (TR in task2),ROR time (TR in task3)\r\r\n"
        "sub-02,3,2\r\r\n"
        "sub-03,1,N/A"
    )
    (tmp_path / "LOR_ROR_Timing.csv").write_bytes(table.encode("ascii"))
    info = "Subjects,Age,LOR ESC,Infusion Stop,,\r\r\n,,,,,\r\r\nsub-02,22,1.6,Right,,"
    (tmp_path / "Participant_Info.csv").write_bytes(info.encode("ascii"))
    for participant, shift in (("sub-02", 0.0), ("sub-03", 10.0)):
        folder = tmp_path / "Propofol_Infusion" / participant
        folder.mkdir(parents=True)
        for run in (2, 3):
            values = shift + run + np.arange(4) / 10
            np.savetxt(folder / f"{participant}_task{run}_ESC.1D", values)
    return tmp_path


def test_transitions_skip_blank_lines_and_keep_a_missing_return(tmp_path):
    found = huang.transitions(derivatives(tmp_path))
    assert found == [
        huang.Transition("sub-02", 3, 2),
        huang.Transition("sub-03", 1, None),
    ]


def test_transitions_refuse_a_table_with_other_columns(tmp_path):
    folder = derivatives(tmp_path)
    (folder / "LOR_ROR_Timing.csv").write_text("Subject,ROR,LOR\nsub-02,1,2\n")
    with pytest.raises(ValueError, match="unexpected columns"):
        huang.transitions(folder)


def test_stated_loss_reads_the_column_of_the_authors(tmp_path):
    assert huang.stated_loss(derivatives(tmp_path)) == {"sub-02": 1.6}


def test_concentration_counts_volumes_from_one(tmp_path):
    folder = derivatives(tmp_path)
    assert huang.concentration(folder, "sub-02", 2, "ESC", 3) == pytest.approx(2.2)
    assert huang.concentration(folder, "sub-02", 3, "ESC", 1) == pytest.approx(3.0)
    assert huang.concentration(folder, "sub-03", 3, "ESC", None) == pytest.approx(13.3)
    with pytest.raises(ValueError, match="outside"):
        huang.concentration(folder, "sub-02", 2, "ESC", 5)
    with pytest.raises(ValueError, match="outside"):
        huang.concentration(folder, "sub-02", 2, "ESC", 0)
