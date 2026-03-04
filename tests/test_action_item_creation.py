import json

from sqlmodel import Session, SQLModel, create_engine

from app.db.crud import create_action_item_from_theme
from app.db.models import Theme


def test_action_item_creation_uses_theme_fields():
    engine = create_engine("sqlite://", echo=False)
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        theme = Theme(
            id="theme-1",
            run_id="run-1",
            dataset_id="dataset-1",
            name="Notification Reliability",
            summary="Users report unreliable notifications.",
            priority_score=82.5,
            evidence_count=6,
            avg_similarity=0.73,
            settings_json="{}",
        )
        session.add(theme)
        session.commit()

        action_item = create_action_item_from_theme(
            session,
            theme=theme,
            team_name="Mobile Platform",
            status="open",
            evidence_row_ids=["P01", "P16"],
        )

        assert action_item.title == theme.name
        assert action_item.description == theme.summary
        assert action_item.priority_score == theme.priority_score
        assert action_item.team_name == "Mobile Platform"
        assert json.loads(action_item.evidence_row_ids_json) == ["P01", "P16"]
