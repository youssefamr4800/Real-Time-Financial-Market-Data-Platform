
class CompanyPeersValidator:

    def validate(self, record: dict) -> dict:

        errors = []

        metadata = record.get("metadata", {})
        peers = record.get("data")

        requested_symbol = metadata.get("symbol")

        if not isinstance(requested_symbol, str) or not requested_symbol.strip():
            errors.append("Missing or invalid requested symbol")

        if not isinstance(peers, list):
            errors.append("Peers response must be a list")

        else:
            for index, peer in enumerate(peers):

                if not isinstance(peer, str) or not peer.strip():
                    errors.append(
                        f"Peer at index {index} must be a non-empty string"
                    )

            if requested_symbol in peers:
                # Finnhub may include the requested company itself.
                pass

        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }
