from datetime import datetime

from exceptions import InvalidStatusTransitionError
from repository import TicketRepository
from schemes import TicketCreate, Ticket, TicketUpdate, TicketPage, TicketStatus, Priority, ALLOWED_TRANSITIONS
from config import Settings

class TicketService:
    def __init__(self, repository: TicketRepository, settings: Settings) -> None:
        self._repository = repository
        self._settings = settings

    def create_ticket(self, payload: TicketCreate) -> Ticket:
        ticket = Ticket(
            id = self._repository.next_id(),
            title = payload.title,
            description = payload.description,
            priority = payload.priority,
            status = TicketStatus.open,
            assignee = payload.assignee,
            created_at = datetime.now()
            )
        return self._repository.add(ticket)

    def get_ticket(self, ticket_id: int) -> Ticket:
        return self._repository.get(ticket_id)

    def list_tickets(
        self,
        sort_by: str,
        order: str,
        page: int,
        page_size: int | None,
    ) -> TicketPage:
        actualPageSize = min(page_size or self._settings.default_page_size, self._settings.max_page_size)

        tickets = self._repository.list_all()

        if sort_by == "priority":
            priority_order = {
                Priority.low: 0,
                Priority.normal: 1,
                Priority.high: 2,
                Priority.urgent: 3
            }
            tickets = tickets.sort(
                key = lambda ticket: priority_order[ticket.priority],
                reverse = order == "desc"
            )
        else:
            tickets = tickets.sort(
                key = lambda ticket: ticket.created_at,
                reverse = order == "desc"
            )

        total = len(tickets)
        start = (page - 1) * actualPageSize
        items = tickets[start : start + actualPageSize]
        return TicketPage(
            items = items,
            total = total,
            page = page,
            page_size = actualPageSize,
        )

    def update_ticket(self, ticket_id: int, changes: TicketUpdate) -> Ticket:
        ticket = self._repository.get(ticket_id)

        newStatus = changes.status

        if newStatus is not None and newStatus != ticket.status and newStatus not in ALLOWED_TRANSITIONS[ticket.status]:
            raise InvalidStatusTransitionError(ticket.status, newStatus)

        return self._repository.update(ticket.model_copy(update = changes))

    def delete_ticket(self, ticket_id: int) -> None:
        self._repository.delete(ticket_id)