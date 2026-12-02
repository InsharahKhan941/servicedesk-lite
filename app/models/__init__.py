from .catalog import Category, SlaPolicy
from .changes import ApprovalDecision, ApprovalRound, ChangeDetail, TeamApprover
from .directory import AppSetting, DirectorySyncRun
from .history import AccountHistory, AuditLog, TicketHistory
from .identity import Role, Team, TeamMember, User, UserRole
from .tickets import Notification, Ticket, TicketAttachment, TicketComment, ticket_number_seq

APPEND_ONLY_TABLES = ("ticket_history", "account_history", "audit_logs", "directory_sync_runs")

__all__ = [
    "AccountHistory", "AppSetting", "ApprovalDecision", "ApprovalRound", "ChangeDetail", "TeamApprover", "AuditLog", "DirectorySyncRun", "Category", "Notification", "Role", "SlaPolicy", "Team", "TeamMember",
    "Ticket", "TicketAttachment", "TicketComment", "TicketHistory", "User", "UserRole",
    "APPEND_ONLY_TABLES", "ticket_number_seq",
]
