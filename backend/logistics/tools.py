from .service import LogisticsService


class LogisticsTools:
    def __init__(self, service: LogisticsService):
        self.service = service

    def find_shipment(self, query: str) -> dict:
        """
        Find a shipment using either:
        - KWE shipment ID
        - PO number
        - Invoice number
        - AWB/B/L
        - Customs declaration number
        - Permit number
        """

        result = self.service.find_shipment(query)

        if not result:
            return {
                "success": False,
                "error": f"No shipment found for reference: {query}",
            }

        return {
            "success": True,
            "data": result,
        }

    def check_missing_documents(
        self,
        shipment_id: str,
    ) -> dict:
        """
        Check whether a shipment has all documents expected
        for its current transport mode.
        """

        result = self.service.check_missing_documents(
            shipment_id
        )

        if result is None:
            return {
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            }

        return {
            "success": True,
            "data": result,
        }

    def get_shipment(self, shipment_id: str) -> dict:
        """
        Retrieve shipment details, references and documents.
        """

        result = self.service.get_shipment_summary(shipment_id)

        if not result:
            return {
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            }

        return {
            "success": True,
            "data": result,
        }

    def get_customer_documents(
        self,
        shipment_id: str,
    ) -> dict:
        result = self.service.get_customer_documents(
            shipment_id
        )

        if result is None:
            return {
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            }

        return {
            "success": True,
            "data": result,
        }


    def get_kwe_documents(
        self,
        shipment_id: str,
    ) -> dict:
        result = self.service.get_kwe_documents(
            shipment_id
        )

        if result is None:
            return {
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            }

        return {
            "success": True,
            "data": result,
        }


    def get_customs_documents(
        self,
        shipment_id: str,
    ) -> dict:
        result = self.service.get_customs_documents(
            shipment_id
        )

        if result is None:
            return {
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            }

        return {
            "success": True,
            "data": result,
        }


    def get_government_documents(
        self,
        shipment_id: str,
    ) -> dict:
        result = self.service.get_government_documents(
            shipment_id
        )

        if result is None:
            return {
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            }

        return {
            "success": True,
            "data": result,
        }


    def get_carrier_documents(
        self,
        shipment_id: str,
    ) -> dict:
        result = self.service.get_carrier_documents(
            shipment_id
        )

        if result is None:
            return {
                "success": False,
                "error": f"Shipment {shipment_id} was not found.",
            }

        return {
            "success": True,
            "data": result,
        }