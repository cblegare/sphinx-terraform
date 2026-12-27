from typing import runtime_checkable

from sphinxcontrib_terraform.terraform import (
    HclSignature,
    TerraformResourceSignature,
)


def test_protocol():
    a_signature = TerraformResourceSignature(
        "someprovider", "somekind", "somename"
    )

    checkable = runtime_checkable(HclSignature)

    assert isinstance(a_signature, checkable)
