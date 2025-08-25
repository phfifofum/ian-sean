"""
Shared Todo Management Utility

This module provides todo management functionality that can be used across
different workflows and agents in the application. It implements the Claude Code
todo pattern with TodoWrite tool integration.

Usage:
    from src.utils.todo_manager import WorkflowTodoManager, TodoItem
    
    manager = WorkflowTodoManager("onboarding_workflow")
    manager.add_todo("Process documents", "Processing documents")
    manager.complete_current_todo()
"""

from typing import Dict, List, Any, Optional, Literal
from datetime import datetime
from enum import Enum
import uuid
import logging

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

class TodoStatus(str, Enum):
    """Todo status states following Claude Code pattern"""
    PENDING = "pending"
    IN_PROGRESS = "in_progress" 
    COMPLETED = "completed"

class TodoItem(BaseModel):
    """Individual todo item with Claude Code structure"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    content: str = Field(description="Task description (imperative form)")
    active_form: str = Field(description="Present continuous form for display")
    status: TodoStatus = TodoStatus.PENDING
    assigned_worker: Optional[str] = None
    created_timestamp: datetime = Field(default_factory=datetime.now)
    completed_timestamp: Optional[datetime] = None
    workflow_context: Optional[Dict[str, Any]] = None

    def complete(self):
        """Mark this todo as completed"""
        self.status = TodoStatus.COMPLETED
        self.completed_timestamp = datetime.now()
    
    def start(self):
        """Mark this todo as in progress"""
        self.status = TodoStatus.IN_PROGRESS

class WorkflowTodoManager:
    """
    Manages todos for a specific workflow using Claude Code patterns.
    
    This replaces state-based todo management with a clean utility that
    integrates with Claude Code's TodoWrite tool.
    """
    
    def __init__(self, workflow_name: str):
        self.workflow_name = workflow_name
        self.todos: List[TodoItem] = []
        self.current_todo_index = 0
    
    def add_todo(self, content: str, active_form: str, 
                 assigned_worker: Optional[str] = None,
                 workflow_context: Optional[Dict[str, Any]] = None) -> str:
        """Add a new todo to the workflow"""
        todo = TodoItem(
            content=content,
            active_form=active_form,
            assigned_worker=assigned_worker,
            workflow_context=workflow_context
        )
        self.todos.append(todo)
        logger.info(f"Added todo: {content}")
        return todo.id
    
    def get_current_todo(self) -> Optional[TodoItem]:
        """Get the current todo to process"""
        if self.current_todo_index < len(self.todos):
            return self.todos[self.current_todo_index]
        return None
    
    def get_pending_todos(self) -> List[TodoItem]:
        """Get all pending todos"""
        return [todo for todo in self.todos if todo.status == TodoStatus.PENDING]
    
    def get_completed_todos(self) -> List[TodoItem]:
        """Get all completed todos"""
        return [todo for todo in self.todos if todo.status == TodoStatus.COMPLETED]
    
    def start_current_todo(self) -> Optional[TodoItem]:
        """Mark current todo as in progress"""
        current = self.get_current_todo()
        if current and current.status == TodoStatus.PENDING:
            current.start()
            logger.info(f"Started todo: {current.content}")
        return current
    
    def complete_current_todo(self) -> Optional[TodoItem]:
        """Complete current todo and advance to next"""
        current = self.get_current_todo()
        if current:
            current.complete()
            self.current_todo_index += 1
            logger.info(f"Completed todo: {current.content}")
        return current
    
    def get_next_todo(self) -> Optional[TodoItem]:
        """Get the next todo without advancing"""
        next_index = self.current_todo_index + 1
        if next_index < len(self.todos):
            return self.todos[next_index]
        return None
    
    def is_workflow_complete(self) -> bool:
        """Check if all todos are completed"""
        return self.current_todo_index >= len(self.todos)
    
    def get_progress_summary(self) -> Dict[str, Any]:
        """Get workflow progress summary"""
        total = len(self.todos)
        completed = len(self.get_completed_todos())
        
        return {
            "workflow_name": self.workflow_name,
            "total_todos": total,
            "completed_todos": completed,
            "remaining_todos": total - completed,
            "progress_percentage": (completed / total * 100) if total > 0 else 0,
            "current_todo": self.get_current_todo().content if self.get_current_todo() else None,
            "is_complete": self.is_workflow_complete()
        }
    
    def to_claude_code_format(self) -> List[Dict[str, str]]:
        """Convert todos to Claude Code TodoWrite format"""
        return [
            {
                "content": todo.content,
                "status": todo.status.value,
                "activeForm": todo.active_form
            }
            for todo in self.todos
        ]

# Convenience functions for common patterns
def create_onboarding_workflow_todos() -> WorkflowTodoManager:
    """Create standard onboarding workflow todos"""
    manager = WorkflowTodoManager("kyc_onboarding")
    
    # Define the standard onboarding sequence
    todo_sequence = [
        ("Assess customer documents and identity verification requirements", 
         "Assessing customer documents and identity verification requirements",
         "document_assessment_worker"),
        ("Perform KYC verification with third-party providers", 
         "Performing KYC verification with third-party providers",
         "kyc_verification_worker"),
        ("Evaluate risk profile and compliance requirements", 
         "Evaluating risk profile and compliance requirements",
         "risk_evaluation_worker"),
        ("Make final onboarding decision based on all assessments", 
         "Making final onboarding decision based on all assessments",
         "decision_making_worker"),
        ("Send appropriate communication to customer", 
         "Sending appropriate communication to customer",
         "communication_worker")
    ]
    
    for content, active_form, worker in todo_sequence:
        manager.add_todo(content, active_form, assigned_worker=worker)
    
    return manager

def sync_with_claude_code_todos(manager: WorkflowTodoManager):
    """Sync workflow todos with Claude Code TodoWrite tool"""
    try:
        # This would integrate with the actual TodoWrite tool
        # For now, we'll just log the sync
        todos_format = manager.to_claude_code_format()
        logger.info(f"Syncing {len(todos_format)} todos with Claude Code")
        # In a real implementation:
        # TodoWrite(todos=todos_format)
        return True
    except Exception as e:
        logger.error(f"Failed to sync todos with Claude Code: {e}")
        return False