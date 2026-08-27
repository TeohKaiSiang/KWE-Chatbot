REQUIRED_DOCUMENTS = {
    ("AIR", "EXPORT"): {
        "COMMERCIAL_INVOICE",
        "PACKING_LIST",
        "AIR_WAYBILL",
        "CUSTOMS_FORM_K2_EXPORT",
    },

    ("AIR", "IMPORT"): {
        "COMMERCIAL_INVOICE",
        "PACKING_LIST",
        "AIR_WAYBILL",
        "CUSTOMS_FORM_K1_IMPORT",
    },

    ("SEA", "EXPORT"): {
        "COMMERCIAL_INVOICE",
        "PACKING_LIST",
        "BILL_OF_LADING",
        "CUSTOMS_FORM_K2_EXPORT",
    },

    ("SEA", "IMPORT"): {
        "COMMERCIAL_INVOICE",
        "PACKING_LIST",
        "BILL_OF_LADING",
        "CUSTOMS_FORM_K1_IMPORT",
    },

    ("WAREHOUSE", "WAREHOUSE_TRANSFER"): {
        "WAREHOUSE_RECEIPT",
        "GOODS_RECEIVED_NOTE",
        "INVENTORY_REPORT",
        "CUSTOMS_FORM_K8",
    },
}


def get_required_documents(
    transport_mode: str,
    shipment_direction: str,
) -> set[str]:

    return REQUIRED_DOCUMENTS.get(
        (
            transport_mode.upper(),
            shipment_direction.upper(),
        ),
        set(),
    )