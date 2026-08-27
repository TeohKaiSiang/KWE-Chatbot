from __future__ import annotations

from ..db import ChatStore


# ============================================================
# MALAYSIA REGULATORY / OGA DOCUMENT CATALOG
# ============================================================
#
# IMPORTANT:
# These documents are NOT required for every shipment.
# Applicability depends on:
# - import/export
# - transport mode
# - HS code
# - cargo type
# - controlled/restricted goods
# - bonded/free-zone movement
# - destination/origin
#
# Later, our compliance engine + RAG will decide which apply.
# ============================================================

MALAYSIA_OGA_DOCUMENT_CATALOG = {
    "RMCD": [
        "CUSTOMS_FORM_K1_IMPORT",
        "CUSTOMS_FORM_K2_EXPORT",
        "CUSTOMS_FORM_K3",
        "CUSTOMS_FORM_K8",
        "CUSTOMS_RELEASE",
        "DUTY_TAX_ASSESSMENT",
    ],

    "MITI": [
        "APPROVED_PERMIT",
        "CERTIFICATE_OF_ORIGIN",
        "STRATEGIC_TRADE_PERMIT",
        "DELIVERY_VERIFICATION_STATEMENT",
    ],

    "MAQIS": [
        "IMPORT_PERMIT",
        "EXPORT_PERMIT",
        "PHYTOSANITARY_CERTIFICATE",
        "HEALTH_CERTIFICATE",
        "QUARANTINE_RELEASE",
    ],

    "MOH": [
        "FOSIM_IMPORT_APPROVAL",
        "FOOD_HEALTH_CERTIFICATE",
        "CERTIFICATE_OF_ANALYSIS",
        "FOOD_IMPORT_SUPPORTING_APPROVAL",
    ],
}


# ============================================================
# SHARED HELPER
# ============================================================

def _seed_shipment(
    store: ChatStore,
    *,
    shipment_id: str,
    customer_name: str,
    transport_mode: str,
    shipment_direction: str,
    origin: str,
    destination: str,
    status: str,
    references: list[tuple[str, str]],
    documents: list[tuple[str, str, str, str]],
) -> None:
    """
    Insert one complete mock logistics shipment.

    Safe to run repeatedly because an existing shipment
    will not be inserted again.
    """

    if store.get_shipment(shipment_id):
        return

    store.create_shipment(
        shipment_id=shipment_id,
        customer_name=customer_name,
        transport_mode=transport_mode,
        shipment_direction=shipment_direction,
        origin=origin,
        destination=destination,
        status=status,
    )

    for reference_type, reference_value in references:
        store.add_shipment_reference(
            shipment_id=shipment_id,
            reference_type=reference_type,
            reference_value=reference_value,
        )

    for (
        document_id,
        document_type,
        document_name,
        source_type,
    ) in documents:
        store.add_document(
            document_id=document_id,
            shipment_id=shipment_id,
            document_type=document_type,
            document_name=document_name,
            source_type=source_type,
        )


# ============================================================
# 1. AIR FREIGHT FORWARDING
# ============================================================

def seed_air_freight(store: ChatStore) -> None:
    """
    Mock international air-freight export shipment.

    Malaysia -> Japan
    """

    _seed_shipment(
        store,
        shipment_id="KWE-AIR-A00001",
        customer_name="ABC Electronics Sdn Bhd",
        transport_mode="AIR",
        shipment_direction="EXPORT",
        origin="Kuala Lumpur, Malaysia",
        destination="Tokyo, Japan",
        status="CUSTOMS_CLEARED",

        references=[
            (
                "PO_NUMBER",
                "PO-AIR-A00001",
            ),
            (
                "INVOICE_NUMBER",
                "INV-AIR-A00001",
            ),
            (
                "BOOKING_NUMBER",
                "BK-AIR-A00001",
            ),
            (
                "AWB_NUMBER",
                "232-12345675",
            ),
            (
                "CUSTOMS_DECLARATION_NUMBER",
                "K2-AIR-A00001",
            ),
            (
                "CO_NUMBER",
                "CO-AIR-A00001",
            ),
        ],

        documents=[
            # ------------------------------------------------
            # CUSTOMER
            # ------------------------------------------------

            (
                "AIR-DOC-001",
                "PURCHASE_ORDER",
                "Purchase Order PO-AIR-A00001",
                "CUSTOMER",
            ),

            (
                "AIR-DOC-002",
                "COMMERCIAL_INVOICE",
                "Commercial Invoice INV-AIR-A00001",
                "CUSTOMER",
            ),

            (
                "AIR-DOC-003",
                "PACKING_LIST",
                "Customer Packing List",
                "CUSTOMER",
            ),

            (
                "AIR-DOC-004",
                "SHIPPING_INSTRUCTION",
                "Air Freight Shipping Instruction",
                "CUSTOMER",
            ),

            # ------------------------------------------------
            # KWE
            # ------------------------------------------------

            (
                "AIR-DOC-005",
                "BOOKING_CONFIRMATION",
                "KWE Air Freight Booking Confirmation",
                "KWE",
            ),

            (
                "AIR-DOC-006",
                "HOUSE_AIR_WAYBILL",
                "KWE House Air Waybill",
                "KWE",
            ),

            # ------------------------------------------------
            # AIRLINE / CARRIER
            # ------------------------------------------------

            (
                "AIR-DOC-007",
                "AIR_WAYBILL",
                "Master Air Waybill 232-12345675",
                "CARRIER",
            ),

            (
                "AIR-DOC-008",
                "AIR_CARGO_MANIFEST",
                "Air Cargo Manifest",
                "CARRIER",
            ),

            # ------------------------------------------------
            # ROYAL MALAYSIAN CUSTOMS
            # ------------------------------------------------

            (
                "AIR-DOC-009",
                "CUSTOMS_FORM_K2_EXPORT",
                "Malaysia Customs Export Declaration K2",
                "CUSTOMS_RMCD",
            ),

            (
                "AIR-DOC-010",
                "CUSTOMS_RELEASE",
                "RMCD Export Clearance",
                "CUSTOMS_RMCD",
            ),

            # ------------------------------------------------
            # MITI - example where origin document applies
            # ------------------------------------------------

            (
                "AIR-DOC-011",
                "CERTIFICATE_OF_ORIGIN",
                "Certificate of Origin CO-AIR-A00001",
                "GOVERNMENT_MITI",
            ),
        ],
    )


# ============================================================
# 2. OCEAN FREIGHT FORWARDING
# ============================================================

def seed_ocean_freight(store: ChatStore) -> None:
    """
    Mock international sea-freight import shipment.

    China -> Malaysia
    """

    _seed_shipment(
        store,
        shipment_id="KWE-SEA-A00001",
        customer_name="XYZ Machinery Sdn Bhd",
        transport_mode="SEA",
        shipment_direction="IMPORT",
        origin="Shanghai, China",
        destination="Port Klang, Malaysia",
        status="ARRIVED_PORT",

        references=[
            (
                "PO_NUMBER",
                "PO-SEA-A00001",
            ),
            (
                "INVOICE_NUMBER",
                "INV-SEA-A00001",
            ),
            (
                "BOOKING_NUMBER",
                "BK-SEA-A00001",
            ),
            (
                "BL_NUMBER",
                "BL-SEA-A00001",
            ),
            (
                "CONTAINER_NUMBER",
                "MSCU1234567",
            ),
            (
                "CUSTOMS_DECLARATION_NUMBER",
                "K1-SEA-A00001",
            ),
        ],

        documents=[
            # CUSTOMER / SHIPPER

            (
                "SEA-DOC-001",
                "PURCHASE_ORDER",
                "Purchase Order PO-SEA-A00001",
                "CUSTOMER",
            ),

            (
                "SEA-DOC-002",
                "COMMERCIAL_INVOICE",
                "Commercial Invoice INV-SEA-A00001",
                "CUSTOMER",
            ),

            (
                "SEA-DOC-003",
                "PACKING_LIST",
                "Commercial Packing List",
                "CUSTOMER",
            ),

            (
                "SEA-DOC-004",
                "SHIPPING_INSTRUCTION",
                "Ocean Shipping Instruction",
                "CUSTOMER",
            ),

            # KWE

            (
                "SEA-DOC-005",
                "BOOKING_CONFIRMATION",
                "KWE Ocean Booking Confirmation",
                "KWE",
            ),

            (
                "SEA-DOC-006",
                "HOUSE_BILL_OF_LADING",
                "KWE House Bill of Lading",
                "KWE",
            ),

            # SHIPPING LINE

            (
                "SEA-DOC-007",
                "BILL_OF_LADING",
                "Master Bill of Lading BL-SEA-A00001",
                "CARRIER",
            ),

            (
                "SEA-DOC-008",
                "SEA_CARGO_MANIFEST",
                "Sea Cargo Manifest",
                "CARRIER",
            ),

            (
                "SEA-DOC-009",
                "ARRIVAL_NOTICE",
                "Carrier Arrival Notice",
                "CARRIER",
            ),

            (
                "SEA-DOC-010",
                "DELIVERY_ORDER",
                "Carrier Delivery Order",
                "CARRIER",
            ),

            # CUSTOMS

            (
                "SEA-DOC-011",
                "CUSTOMS_FORM_K1_IMPORT",
                "Malaysia Customs Import Declaration K1",
                "CUSTOMS_RMCD",
            ),

            (
                "SEA-DOC-012",
                "DUTY_TAX_ASSESSMENT",
                "Customs Duty and Tax Assessment",
                "CUSTOMS_RMCD",
            ),

            (
                "SEA-DOC-013",
                "CUSTOMS_RELEASE",
                "RMCD Import Clearance",
                "CUSTOMS_RMCD",
            ),
        ],
    )


# ============================================================
# 3. CONTRACT LOGISTICS / 3PL
# ============================================================

def seed_contract_logistics(store: ChatStore) -> None:
    """
    Mock bonded 3PL warehouse movement.

    This deliberately includes K8 because this scenario
    involves customs-controlled / bonded goods movement.
    """

    _seed_shipment(
        store,
        shipment_id="KWE-WHS-A00001",
        customer_name="Global Retail Malaysia Sdn Bhd",
        transport_mode="WAREHOUSE",
        shipment_direction="WAREHOUSE_TRANSFER",
        origin="Port Klang",
        destination="KWE Bonded Warehouse Selangor",
        status="IN_WAREHOUSE",

        references=[
            (
                "CUSTOMER_ORDER_NUMBER",
                "ORD-WHS-A00001",
            ),
            (
                "WAREHOUSE_RECEIPT_NUMBER",
                "WR-A00001",
            ),
            (
                "GRN_NUMBER",
                "GRN-A00001",
            ),
            (
                "CUSTOMS_DECLARATION_NUMBER",
                "K8-A00001",
            ),
            (
                "DELIVERY_ORDER_NUMBER",
                "DO-A00001",
            ),
        ],

        documents=[
            # CUSTOMER

            (
                "3PL-DOC-001",
                "WAREHOUSE_INSTRUCTION",
                "Customer Warehouse Instruction",
                "CUSTOMER",
            ),

            (
                "3PL-DOC-002",
                "INBOUND_PACKING_LIST",
                "Inbound Packing List",
                "CUSTOMER",
            ),

            # KWE WAREHOUSE

            (
                "3PL-DOC-003",
                "WAREHOUSE_RECEIPT",
                "KWE Warehouse Receipt WR-A00001",
                "KWE_3PL",
            ),

            (
                "3PL-DOC-004",
                "GOODS_RECEIVED_NOTE",
                "Goods Received Note GRN-A00001",
                "KWE_3PL",
            ),

            (
                "3PL-DOC-005",
                "INVENTORY_REPORT",
                "Warehouse Inventory Report",
                "KWE_3PL",
            ),

            (
                "3PL-DOC-006",
                "PICK_LIST",
                "Warehouse Pick List",
                "KWE_3PL",
            ),

            (
                "3PL-DOC-007",
                "PACKING_CONFIRMATION",
                "Warehouse Packing Confirmation",
                "KWE_3PL",
            ),

            (
                "3PL-DOC-008",
                "DELIVERY_ORDER",
                "KWE Delivery Order DO-A00001",
                "KWE_3PL",
            ),

            (
                "3PL-DOC-009",
                "PROOF_OF_DELIVERY",
                "Proof of Delivery",
                "KWE_3PL",
            ),

            # RMCD - because THIS mock is a bonded movement

            (
                "3PL-DOC-010",
                "CUSTOMS_FORM_K8",
                "Malaysia Customs K8 Movement Declaration",
                "CUSTOMS_RMCD",
            ),
        ],
    )


# ============================================================
# 4. CUSTOMS BROKERAGE
# ============================================================

def seed_customs_brokerage(store: ChatStore) -> None:
    """
    Mock controlled agricultural/food import.

    This demonstrates that customs brokerage can involve
    RMCD plus Other Government Agencies (OGA).
    """

    _seed_shipment(
        store,
        shipment_id="KWE-CUS-A00001",
        customer_name="Malaysia Food Importers Sdn Bhd",
        transport_mode="SEA",
        shipment_direction="IMPORT",
        origin="Thailand",
        destination="Port Klang, Malaysia",
        status="GOVERNMENT_APPROVAL_PENDING",

        references=[
            (
                "PO_NUMBER",
                "PO-CUS-A00001",
            ),
            (
                "INVOICE_NUMBER",
                "INV-CUS-A00001",
            ),
            (
                "BL_NUMBER",
                "BL-CUS-A00001",
            ),
            (
                "CUSTOMS_DECLARATION_NUMBER",
                "K1-CUS-A00001",
            ),
            (
                "MAQIS_PERMIT_NUMBER",
                "MQ-PERMIT-A00001",
            ),
            (
                "HEALTH_CERTIFICATE_NUMBER",
                "HC-A00001",
            ),
        ],

        documents=[
            # CUSTOMER / FOREIGN EXPORTER

            (
                "CUS-DOC-001",
                "PURCHASE_ORDER",
                "Purchase Order PO-CUS-A00001",
                "CUSTOMER",
            ),

            (
                "CUS-DOC-002",
                "COMMERCIAL_INVOICE",
                "Commercial Invoice INV-CUS-A00001",
                "CUSTOMER",
            ),

            (
                "CUS-DOC-003",
                "PACKING_LIST",
                "Packing List",
                "CUSTOMER",
            ),

            (
                "CUS-DOC-004",
                "CERTIFICATE_OF_ORIGIN",
                "Certificate of Origin",
                "EXPORTER",
            ),

            # CARRIER

            (
                "CUS-DOC-005",
                "BILL_OF_LADING",
                "Bill of Lading BL-CUS-A00001",
                "CARRIER",
            ),

            (
                "CUS-DOC-006",
                "ARRIVAL_NOTICE",
                "Carrier Arrival Notice",
                "CARRIER",
            ),

            # KWE CUSTOMS BROKERAGE

            (
                "CUS-DOC-007",
                "CUSTOMS_CLEARANCE_INSTRUCTION",
                "Customer Customs Clearance Instruction",
                "KWE_CUSTOMS",
            ),

            # RMCD

            (
                "CUS-DOC-008",
                "CUSTOMS_FORM_K1_IMPORT",
                "Malaysia Customs Import Declaration K1",
                "CUSTOMS_RMCD",
            ),

            (
                "CUS-DOC-009",
                "DUTY_TAX_ASSESSMENT",
                "RMCD Duty and Tax Assessment",
                "CUSTOMS_RMCD",
            ),

            (
                "CUS-DOC-010",
                "CUSTOMS_RELEASE",
                "RMCD Customs Release",
                "CUSTOMS_RMCD",
            ),

            # MAQIS

            (
                "CUS-DOC-011",
                "MAQIS_IMPORT_PERMIT",
                "MAQIS Import Permit MQ-PERMIT-A00001",
                "GOVERNMENT_MAQIS",
            ),

            (
                "CUS-DOC-012",
                "PHYTOSANITARY_CERTIFICATE",
                "Phytosanitary Certificate",
                "GOVERNMENT_MAQIS",
            ),

            (
                "CUS-DOC-013",
                "MAQIS_INSPECTION_RELEASE",
                "MAQIS Inspection and Release",
                "GOVERNMENT_MAQIS",
            ),

            # MINISTRY OF HEALTH

            (
                "CUS-DOC-014",
                "FOOD_HEALTH_CERTIFICATE",
                "Food Health Certificate HC-A00001",
                "GOVERNMENT_MOH",
            ),

            (
                "CUS-DOC-015",
                "CERTIFICATE_OF_ANALYSIS",
                "Food Certificate of Analysis",
                "GOVERNMENT_MOH",
            ),

            (
                "CUS-DOC-016",
                "FOSIM_IMPORT_APPROVAL",
                "MOH FoSIM Import Approval",
                "GOVERNMENT_MOH",
            ),
        ],
    )



# ============================================================
# 5. QA / DEMO SHIPMENT SCENARIOS
# ============================================================
#
# These use normal-looking operational IDs so the demo does not
# expose implementation labels such as TEST / COMPLETE / MISSING.
#
# Scenario mapping:
#   KWE-AIR-A00002 -> complete AIR export; useful for PDF consistency tests
#   KWE-AIR-A00003 -> AIR import with no documents
#   KWE-SEA-A00002 -> SEA import deliberately missing B/L + K1
#   KWE-SEA-A00003 -> delivered SEA import with complete required docs
#   KWE-WHS-A00002 -> warehouse movement with partial documentation
#   KWE-CUS-A00002 -> customs/OGA case awaiting government approval
# ============================================================


def seed_air_complete_demo(store: ChatStore) -> None:
    """Complete AIR export used for normal document/completeness checks."""
    _seed_shipment(
        store,
        shipment_id="KWE-AIR-A00002",
        customer_name="Precision Components Malaysia Sdn Bhd",
        transport_mode="AIR",
        shipment_direction="EXPORT",
        origin="Kuala Lumpur, Malaysia",
        destination="Osaka, Japan",
        status="READY_FOR_DEPARTURE",
        references=[
            ("PO_NUMBER", "PO-AIR-A00002"),
            ("INVOICE_NUMBER", "INV-AIR-A00002"),
            ("BOOKING_NUMBER", "BK-AIR-A00002"),
            ("AWB_NUMBER", "232-12345002"),
            ("CUSTOMS_DECLARATION_NUMBER", "K2-AIR-A00002"),
        ],
        documents=[
            ("AIR2-DOC-001", "COMMERCIAL_INVOICE", "Commercial Invoice INV-AIR-A00002", "CUSTOMER"),
            ("AIR2-DOC-002", "PACKING_LIST", "Packing List", "CUSTOMER"),
            ("AIR2-DOC-003", "AIR_WAYBILL", "Air Waybill 232-12345002", "CARRIER"),
            ("AIR2-DOC-004", "CUSTOMS_FORM_K2_EXPORT", "Malaysia Customs Export Declaration K2", "CUSTOMS_RMCD"),
        ],
    )


def seed_air_no_documents(store: ChatStore) -> None:
    """AIR import with shipment/reference data but no uploaded documents."""
    _seed_shipment(
        store,
        shipment_id="KWE-AIR-A00003",
        customer_name="Nova Medical Devices Sdn Bhd",
        transport_mode="AIR",
        shipment_direction="IMPORT",
        origin="Seoul, South Korea",
        destination="Kuala Lumpur, Malaysia",
        status="DOCUMENTS_PENDING",
        references=[
            ("PO_NUMBER", "PO-AIR-A00003"),
            ("INVOICE_NUMBER", "INV-AIR-A00003"),
            ("AWB_NUMBER", "180-12345003"),
        ],
        documents=[],
    )


def seed_sea_missing_documents(store: ChatStore) -> None:
    """SEA import deliberately missing Bill of Lading and K1 declaration."""
    _seed_shipment(
        store,
        shipment_id="KWE-SEA-A00002",
        customer_name="Apex Industrial Systems Sdn Bhd",
        transport_mode="SEA",
        shipment_direction="IMPORT",
        origin="Shenzhen, China",
        destination="Port Klang, Malaysia",
        status="DOCUMENTS_PENDING",
        references=[
            ("PO_NUMBER", "PO-SEA-A00002"),
            ("INVOICE_NUMBER", "INV-SEA-A00002"),
            ("BOOKING_NUMBER", "BK-SEA-A00002"),
            ("BL_NUMBER", "BL-SEA-A00002"),
            ("CONTAINER_NUMBER", "TGHU1234502"),
        ],
        documents=[
            ("SEA2-DOC-001", "COMMERCIAL_INVOICE", "Commercial Invoice INV-SEA-A00002", "CUSTOMER"),
            ("SEA2-DOC-002", "PACKING_LIST", "Packing List", "CUSTOMER"),
        ],
    )


def seed_sea_delivered_complete(store: ChatStore) -> None:
    """Completed SEA import with all core required documents."""
    _seed_shipment(
        store,
        shipment_id="KWE-SEA-A00003",
        customer_name="Orion Manufacturing Sdn Bhd",
        transport_mode="SEA",
        shipment_direction="IMPORT",
        origin="Busan, South Korea",
        destination="Port Klang, Malaysia",
        status="DELIVERED",
        references=[
            ("PO_NUMBER", "PO-SEA-A00003"),
            ("INVOICE_NUMBER", "INV-SEA-A00003"),
            ("BL_NUMBER", "BL-SEA-A00003"),
            ("CONTAINER_NUMBER", "MSCU1234503"),
            ("CUSTOMS_DECLARATION_NUMBER", "K1-SEA-A00003"),
        ],
        documents=[
            ("SEA3-DOC-001", "COMMERCIAL_INVOICE", "Commercial Invoice INV-SEA-A00003", "CUSTOMER"),
            ("SEA3-DOC-002", "PACKING_LIST", "Packing List", "CUSTOMER"),
            ("SEA3-DOC-003", "BILL_OF_LADING", "Bill of Lading BL-SEA-A00003", "CARRIER"),
            ("SEA3-DOC-004", "CUSTOMS_FORM_K1_IMPORT", "Malaysia Customs Import Declaration K1", "CUSTOMS_RMCD"),
            ("SEA3-DOC-005", "CUSTOMS_RELEASE", "RMCD Customs Release", "CUSTOMS_RMCD"),
            ("SEA3-DOC-006", "DELIVERY_ORDER", "Carrier Delivery Order", "CARRIER"),
            ("SEA3-DOC-007", "PROOF_OF_DELIVERY", "Proof of Delivery", "KWE"),
        ],
    )


def seed_warehouse_partial(store: ChatStore) -> None:
    """Warehouse/3PL movement with deliberately partial warehouse documentation."""
    _seed_shipment(
        store,
        shipment_id="KWE-WHS-A00002",
        customer_name="Metro Retail Distribution Sdn Bhd",
        transport_mode="WAREHOUSE",
        shipment_direction="WAREHOUSE_TRANSFER",
        origin="Port Klang",
        destination="KWE Bonded Warehouse Selangor",
        status="DOCUMENTS_PENDING",
        references=[
            ("CUSTOMER_ORDER_NUMBER", "ORD-WHS-A00002"),
            ("WAREHOUSE_RECEIPT_NUMBER", "WR-A00002"),
            ("GRN_NUMBER", "GRN-A00002"),
            ("CUSTOMS_DECLARATION_NUMBER", "K8-A00002"),
        ],
        documents=[
            ("WHS2-DOC-001", "WAREHOUSE_INSTRUCTION", "Customer Warehouse Instruction", "CUSTOMER"),
            ("WHS2-DOC-002", "WAREHOUSE_RECEIPT", "KWE Warehouse Receipt WR-A00002", "KWE_3PL"),
        ],
    )


def seed_customs_pending_demo(store: ChatStore) -> None:
    """Customs brokerage case where OGA/government approval is still pending."""
    _seed_shipment(
        store,
        shipment_id="KWE-CUS-A00002",
        customer_name="Fresh Harvest Imports Sdn Bhd",
        transport_mode="SEA",
        shipment_direction="IMPORT",
        origin="Vietnam",
        destination="Port Klang, Malaysia",
        status="GOVERNMENT_APPROVAL_PENDING",
        references=[
            ("PO_NUMBER", "PO-CUS-A00002"),
            ("INVOICE_NUMBER", "INV-CUS-A00002"),
            ("BL_NUMBER", "BL-CUS-A00002"),
            ("CUSTOMS_DECLARATION_NUMBER", "K1-CUS-A00002"),
            ("MAQIS_PERMIT_NUMBER", "MQ-PERMIT-A00002"),
        ],
        documents=[
            ("CUS2-DOC-001", "COMMERCIAL_INVOICE", "Commercial Invoice INV-CUS-A00002", "CUSTOMER"),
            ("CUS2-DOC-002", "PACKING_LIST", "Packing List", "CUSTOMER"),
            ("CUS2-DOC-003", "BILL_OF_LADING", "Bill of Lading BL-CUS-A00002", "CARRIER"),
            ("CUS2-DOC-004", "CUSTOMS_FORM_K1_IMPORT", "Malaysia Customs Import Declaration K1", "CUSTOMS_RMCD"),
            ("CUS2-DOC-005", "MAQIS_IMPORT_PERMIT", "MAQIS Import Permit MQ-PERMIT-A00002", "GOVERNMENT_MAQIS"),
        ],
    )


def seed_demo_test_scenarios(store: ChatStore) -> None:
    seed_air_complete_demo(store)
    seed_air_no_documents(store)
    seed_sea_missing_documents(store)
    seed_sea_delivered_complete(store)
    seed_warehouse_partial(store)
    seed_customs_pending_demo(store)


# ============================================================
# MAIN SEED FUNCTION
# ============================================================

def seed_mock_logistics(store: ChatStore) -> None:
    """
    Seed all logistics service scenarios.
    """

    seed_air_freight(store)
    seed_ocean_freight(store)
    seed_contract_logistics(store)
    seed_customs_brokerage(store)
    seed_demo_test_scenarios(store)