"""
Meeting Booking Agent

Handles incoming replies and converts interest into booked meetings.
Monitors inboxes, categorizes sentiment, and manages calendar booking.
"""

from .agent import MeetingBookingAgent
from .models import ReplyIntent, BookingProposal, MeetingDetails

__all__ = ["MeetingBookingAgent", "ReplyIntent", "BookingProposal", "MeetingDetails"]
