from errors import ValidationError
from extensions import db

KNIGHT_TYPES = ("regular", "white")
STAT_NAMES = ("strength", "dexterity", "constitution")
MIN_STAT = 0
MAX_STAT = 100
STARTING_STAT_POINTS = 60

LEAGUES = ("bronze", "silver", "gold")

class Knight(db.Model):
    __tablename__ = "knights"
    __table_args__ = (
        db.CheckConstraint("strength BETWEEN 1 AND 100", name="ck_knight_strength"),
        db.CheckConstraint("dexterity BETWEEN 1 AND 100", name="ck_knight_dexterity"),
        db.CheckConstraint("constitution BETWEEN 1 AND 100", name="ck_knight_constitution"),
        db.CheckConstraint("gold_balance >= 0", name="ck_knight_gold_balance"),
    )

    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), primary_key=True)
    knight_type = db.Column(db.Enum(*KNIGHT_TYPES, name="knight_type"), nullable=False)
    league = db.Column(db.Enum(*LEAGUES, name="league"), default="bronze", nullable=False)
    strength = db.Column(db.Integer, nullable=False)
    dexterity = db.Column(db.Integer, nullable=False)
    constitution = db.Column(db.Integer, nullable=False)
    gold_balance = db.Column(db.Integer, default=20, nullable=False)
    gossip_key = db.Column(db.String(255), unique=True)
    key_date = db.Column(db.Date)
    company_id = db.Column(db.Integer, db.ForeignKey("companies.id", use_alter=True, name="fk_knights_company_id"))

    @staticmethod
    def validate_stats(stats: dict):
        for name in STAT_NAMES:
            value = stats.get(name)
            if not isinstance(value, int) or isinstance(value, bool) or not (MIN_STAT <= value <= MAX_STAT):
                raise ValidationError(f"{name} must be an integer from {MIN_STAT} to {MAX_STAT}.")
            total = sum(stats[name] for name in STAT_NAMES)
            if total != STARTING_STAT_POINTS:
                raise ValidationError(
                    f"You must distribute exactly {STARTING_STAT_POINTS} points "
                        f"between strength, dexterity and constitution (you used {total})."
                )

    @staticmethod
    def validate_starting_stats(stats: dict):
        Knight.validate_stats(stats)
        for name in STAT_NAMES:
            if stats[name] > STARTING_STAT_POINTS:
                raise ValidationError(f"{name} must be from {MIN_STAT} to {STARTING_STAT_POINTS}.")
        total = sum(stats[name] for name in STAT_NAMES)
        if total != STARTING_STAT_POINTS:
            raise ValidationError(
                f"You must distribute exactly {STARTING_STAT_POINTS} points "
                f"between strength, dexterity and constitution (you used {total})."
            )

    @staticmethod
    def calculate_league(stats: dict):
        total = sum(stats[name] for name in STAT_NAMES)
        lowest = min(stats[name] for name in STAT_NAMES)
        if total >= 240 and lowest >= 70:
            return "gold"
        if total >= 150 and lowest >= 40:
            return "silver"
        return "bronze"

    def update_league(self, stats = None):
        target_stats = stats if stats is not None else self.get_stats()
        self.league = self.calculate_league(target_stats)
        
    def set_stats(self, stats: dict):
        self.validate_stats(stats)
        self.strength = stats.get("strength")
        self.dexterity = stats.get("dexterity")
        self.constitution = stats.get("constitution")
        self.update_league()


    def get_stats(self) -> dict:
        return {
            "strength": self.strength,
            "dexterity": self.dexterity,
            "constitution": self.constitution,
        }
    