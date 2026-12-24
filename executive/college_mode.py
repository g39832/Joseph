import json
import logging
import uuid
from dataclasses import dataclass, field, asdict
from datetime import datetime, date, timedelta
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

DATA_DIR = Path("data")
COURSES_FILE = DATA_DIR / "courses.json"


@dataclass
class Assignment:
    name: str
    due_date: Optional[str] = None
    max_points: Optional[float] = None
    score: Optional[float] = None
    status: str = "pending"
    notes: str = ""

    def is_due_soon(self, days: int = 2) -> bool:
        if not self.due_date:
            return False
        try:
            due = datetime.fromisoformat(self.due_date).date()
            return date.today() <= due <= date.today() + timedelta(days=days)
        except (ValueError, TypeError):
            return False

    def is_due_today(self) -> bool:
        if not self.due_date:
            return False
        try:
            return datetime.fromisoformat(self.due_date).date() == date.today()
        except (ValueError, TypeError):
            return False

    def is_overdue(self) -> bool:
        if not self.due_date or self.status == "submitted":
            return False
        try:
            return datetime.fromisoformat(self.due_date).date() < date.today()
        except (ValueError, TypeError):
            return False

    def days_until_due(self) -> Optional[int]:
        if not self.due_date:
            return None
        try:
            due = datetime.fromisoformat(self.due_date).date()
            return (due - date.today()).days
        except (ValueError, TypeError):
            return None


@dataclass
class Exam:
    name: str
    date_str: Optional[str] = None
    weight: Optional[float] = None
    score: Optional[float] = None
    topics: list[str] = field(default_factory=list)
    notes: str = ""

    @property
    def exam_date(self) -> Optional[date]:
        if not self.date_str:
            return None
        try:
            return datetime.fromisoformat(self.date_str).date()
        except (ValueError, TypeError):
            return None

    def days_until(self) -> Optional[int]:
        d = self.exam_date
        if d is None:
            return None
        return (d - date.today()).days

    def is_upcoming(self, days: int = 7) -> bool:
        d = self.days_until()
        return d is not None and 0 <= d <= days

    def is_past(self) -> bool:
        d = self.exam_date
        return d is not None and d < date.today()


@dataclass
class Course:
    name: str
    professor: str = ""
    semester: str = ""
    assignments: list[Assignment] = field(default_factory=list)
    exams: list[Exam] = field(default_factory=list)
    notes: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "professor": self.professor,
            "semester": self.semester,
            "assignments": [asdict(a) for a in self.assignments],
            "exams": [asdict(e) for e in self.exams],
            "notes": self.notes,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Course":
        assignments = [Assignment(**a) for a in data.get("assignments", [])]
        exams = [Exam(**e) for e in data.get("exams", [])]
        return cls(
            name=data["name"],
            professor=data.get("professor", ""),
            semester=data.get("semester", ""),
            assignments=assignments,
            exams=exams,
            notes=data.get("notes", []),
        )


class CollegeMode:
    def __init__(self, data_dir: Optional[Path] = None):
        self._data_dir = data_dir or DATA_DIR
        self._file = self._data_dir / "courses.json"
        self._courses: list[Course] = []
        self._ensure_data_dir()
        self._load()

    def _ensure_data_dir(self):
        self._data_dir.mkdir(parents=True, exist_ok=True)

    def _load(self):
        if self._file.exists():
            try:
                with open(self._file, "r") as f:
                    data = json.load(f)
                self._courses = [Course.from_dict(c) for c in data]
            except Exception as e:
                logger.error(f"Failed to load courses: {e}")
                self._courses = []

    def _save(self):
        try:
            with open(self._file, "w") as f:
                json.dump([c.to_dict() for c in self._courses], f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save courses: {e}")

    def add_course(self, name: str, professor: str = "", semester: str = "") -> Course:
        course = Course(name=name, professor=professor, semester=semester)
        self._courses.append(course)
        self._save()
        logger.info(f"Course added: {name}")
        return course

    def remove_course(self, name: str) -> bool:
        for i, c in enumerate(self._courses):
            if c.name == name:
                self._courses.pop(i)
                self._save()
                return True
        return False

    def get_course(self, name: str) -> Optional[Course]:
        for c in self._courses:
            if c.name == name:
                return c
        return None

    def get_all_courses(self) -> list[Course]:
        return list(self._courses)

    def add_assignment(self, course_name: str, name: str, due_date: Optional[str] = None, max_points: Optional[float] = None) -> Optional[Assignment]:
        course = self.get_course(course_name)
        if not course:
            return None
        assignment = Assignment(name=name, due_date=due_date, max_points=max_points)
        course.assignments.append(assignment)
        self._save()
        logger.info(f"Assignment added: {name} for {course_name}")
        return assignment

    def update_assignment_score(self, course_name: str, assignment_name: str, score: float) -> bool:
        course = self.get_course(course_name)
        if not course:
            return False
        for a in course.assignments:
            if a.name == assignment_name:
                a.score = score
                a.status = "submitted" if score is not None else a.status
                self._save()
                return True
        return False

    def add_exam(self, course_name: str, name: str, date_str: Optional[str] = None, weight: Optional[float] = None, topics: Optional[list[str]] = None) -> Optional[Exam]:
        course = self.get_course(course_name)
        if not course:
            return None
        exam = Exam(name=name, date_str=date_str, weight=weight, topics=topics or [])
        course.exams.append(exam)
        self._save()
        logger.info(f"Exam added: {name} for {course_name}")
        return exam

    def update_exam_score(self, course_name: str, exam_name: str, score: float) -> bool:
        course = self.get_course(course_name)
        if not course:
            return False
        for e in course.exams:
            if e.name == exam_name:
                e.score = score
                self._save()
                return True
        return False

    def add_note(self, course_name: str, title: str, content: str = "") -> bool:
        course = self.get_course(course_name)
        if not course:
            return False
        note = {
            "id": str(uuid.uuid4())[:8],
            "title": title,
            "content": content,
            "created_at": datetime.now().isoformat(),
        }
        course.notes.append(note)
        self._save()
        return True

    def get_upcoming_assignments(self, days: int = 7) -> list[tuple[Course, Assignment]]:
        results = []
        for c in self._courses:
            for a in c.assignments:
                if a.status == "submitted":
                    continue
                d = a.days_until_due()
                if d is not None and 0 <= d <= days:
                    results.append((c, a))
        return sorted(results, key=lambda x: x[1].days_until_due() or 999)

    def get_upcoming_exams(self, days: int = 14) -> list[tuple[Course, Exam]]:
        results = []
        for c in self._courses:
            for e in c.exams:
                d = e.days_until()
                if d is not None and 0 <= d <= days:
                    results.append((c, e))
        return sorted(results, key=lambda x: x[1].days_until() or 999)

    def get_overdue_assignments(self) -> list[tuple[Course, Assignment]]:
        results = []
        for c in self._courses:
            for a in c.assignments:
                if a.is_overdue():
                    results.append((c, a))
        return results

    def get_stalled_courses(self, days_no_activity: int = 14) -> list[Course]:
        cutoff = (datetime.now() - timedelta(days=days_no_activity)).isoformat()
        stalled = []
        for c in self._courses:
            has_recent = any(
                n.get("created_at", "") >= cutoff for n in c.notes
            )
            if not has_recent and not any(
                a.is_due_soon(30) or e.is_upcoming(30)
                for a in c.assignments for e in c.exams
            ):
                stalled.append(c)
        return stalled

    def get_assignment_due_today(self) -> list[tuple[Course, Assignment]]:
        results = []
        for c in self._courses:
            for a in c.assignments:
                if a.is_due_today() and a.status != "submitted":
                    results.append((c, a))
        return results

    def get_course_summary(self) -> str:
        if not self._courses:
            return "No courses registered."
        lines = ["## Courses"]
        for c in self._courses:
            pending = [a for a in c.assignments if a.status != "submitted"]
            upcoming_exams = [e for e in c.exams if e.is_upcoming(30)]
            parts = [f"{c.name}"]
            if c.professor:
                parts.append(f"({c.professor})")
            if pending:
                parts.append(f"{len(pending)} pending")
            if upcoming_exams:
                parts.append(f"{len(upcoming_exams)} exams upcoming")
            lines.append(f"- {' '.join(parts)}")
        return "\n".join(lines)

    def get_academic_context(self) -> dict:
        now = date.today()
        upcoming_assignments = self.get_upcoming_assignments(14)
        upcoming_exams = self.get_upcoming_exams(30)
        overdue = self.get_overdue_assignments()
        due_today = self.get_assignment_due_today()
        return {
            "course_count": len(self._courses),
            "upcoming_assignments": [
                {"course": c.name, "name": a.name, "due_date": a.due_date, "days_left": a.days_until_due()}
                for c, a in upcoming_assignments
            ],
            "upcoming_exams": [
                {"course": c.name, "name": e.name, "date": e.date_str, "days_left": e.days_until()}
                for c, e in upcoming_exams
            ],
            "overdue_assignments": [
                {"course": c.name, "name": a.name, "due_date": a.due_date}
                for c, a in overdue
            ],
            "due_today": [
                {"course": c.name, "name": a.name}
                for c, a in due_today
            ],
            "stalled_courses": [c.name for c in self.get_stalled_courses()],
        }
