"""Customer management business logic."""

import copy

from modules.exceptions import (
    DuplicateRecordError,
    IdentifierExhaustedError,
    RecordNotFoundError,
    ValidationError,
)
from modules.storage import StorageManager
from modules.validators import (
    validate_customer_id,
    validate_email,
    validate_mobile,
    validate_name,
)

MAX_CUSTOMER_SEQUENCE = 99999


class CustomerManager:
    """Handles customer creation, listing, searching, and updates."""

    def __init__(self, storage: StorageManager):
        self.storage = storage

    @staticmethod
    def _generate_next_customer_id(customers: list[dict]) -> str:
        """Generate the next sequential BANK00001..BANK99999 identifier."""
        existing_ids = {c["customer_id"] for c in customers}
        max_seq = 0
        for customer in customers:
            seq = int(customer["customer_id"][4:])
            if seq > max_seq:
                max_seq = seq

        next_seq = max_seq + 1
        if next_seq > MAX_CUSTOMER_SEQUENCE:
            raise IdentifierExhaustedError(
                "Customer ID limit (BANK99999) has been reached. Cannot create new customer."
            )

        candidate_id = f"BANK{next_seq:05d}"
        if candidate_id in existing_ids:
            raise IdentifierExhaustedError(
                f"Generated Customer ID '{candidate_id}' already exists."
            )
        return candidate_id

    def create_customer(self, name: str, email: str, mobile: str) -> dict:
        """Validate inputs, enforce uniqueness, generate ID, and persist a new customer."""
        cleaned_name = validate_name(name)
        cleaned_email = validate_email(email)
        cleaned_mobile = validate_mobile(mobile)

        candidate = self.storage.get_candidate_copy()
        email_lower = cleaned_email.lower()

        for existing in candidate["customers"]:
            if existing["email"].lower() == email_lower:
                raise DuplicateRecordError(
                    f"A customer with email '{cleaned_email}' already exists."
                )
            if existing["mobile"] == cleaned_mobile:
                raise DuplicateRecordError(
                    f"A customer with mobile number '{cleaned_mobile}' already exists."
                )

        customer_id = self._generate_next_customer_id(candidate["customers"])
        new_customer = {
            "customer_id": customer_id,
            "name": cleaned_name,
            "email": cleaned_email,
            "mobile": cleaned_mobile,
        }
        candidate["customers"].append(new_customer)
        self.storage.commit_candidate(candidate)
        return copy.deepcopy(new_customer)

    def list_customers(self) -> list[dict]:
        """Return copies of all registered customer records."""
        return copy.deepcopy(self.storage.data["customers"])

    def get_customer_by_id(self, customer_id: str) -> dict:
        """Return the customer matching customer_id, or raise RecordNotFoundError."""
        cleaned_id = validate_customer_id(customer_id)
        for customer in self.storage.data["customers"]:
            if customer["customer_id"] == cleaned_id:
                return copy.deepcopy(customer)
        raise RecordNotFoundError(f"No customer found with ID '{cleaned_id}'.")

    def search_customers(self, search_by: str, query: str) -> list[dict]:
        """Search customers by customer_id, name (case-insensitive substring), email, or mobile."""
        customers = self.storage.data["customers"]

        if search_by == "customer_id":
            cleaned = validate_customer_id(query)
            return [
                copy.deepcopy(c) for c in customers if c["customer_id"] == cleaned
            ]
        if search_by == "name":
            cleaned = validate_name(query).lower()
            return [
                copy.deepcopy(c) for c in customers if cleaned in c["name"].lower()
            ]
        if search_by == "email":
            cleaned = validate_email(query).lower()
            return [
                copy.deepcopy(c) for c in customers if c["email"].lower() == cleaned
            ]
        if search_by == "mobile":
            cleaned = validate_mobile(query)
            return [
                copy.deepcopy(c) for c in customers if c["mobile"] == cleaned
            ]

        raise ValidationError(f"Unsupported search field '{search_by}'.")

    def update_customer(self, customer_id: str, field: str, new_value: str) -> dict:
        """Update name, email, or mobile for an existing customer while preserving ID and links."""
        cleaned_id = validate_customer_id(customer_id)
        if field not in ("name", "email", "mobile"):
            raise ValidationError("Editable customer fields are: name, email, mobile.")

        if field == "name":
            cleaned_value = validate_name(new_value)
        elif field == "email":
            cleaned_value = validate_email(new_value)
        else:
            cleaned_value = validate_mobile(new_value)

        candidate = self.storage.get_candidate_copy()
        target_customer = None
        for customer in candidate["customers"]:
            if customer["customer_id"] == cleaned_id:
                target_customer = customer
                break

        if target_customer is None:
            raise RecordNotFoundError(f"No customer found with ID '{cleaned_id}'.")

        # Exclude the customer being updated when checking email/mobile uniqueness.
        if field == "email":
            value_lower = cleaned_value.lower()
            for other in candidate["customers"]:
                if (
                    other["customer_id"] != cleaned_id
                    and other["email"].lower() == value_lower
                ):
                    raise DuplicateRecordError(
                        f"Email '{cleaned_value}' is already assigned to another customer."
                    )
        elif field == "mobile":
            for other in candidate["customers"]:
                if (
                    other["customer_id"] != cleaned_id
                    and other["mobile"] == cleaned_value
                ):
                    raise DuplicateRecordError(
                        f"Mobile '{cleaned_value}' is already assigned to another customer."
                    )

        target_customer[field] = cleaned_value
        self.storage.commit_candidate(candidate)
        return copy.deepcopy(target_customer)
