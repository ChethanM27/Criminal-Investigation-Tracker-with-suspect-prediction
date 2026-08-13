from django.db import models
from cases.models import Case
from suspects.models import Suspect


class PredictionRun(models.Model):
    """Stores a snapshot each time the ML model is run against a case."""
    case = models.ForeignKey(Case, related_name="prediction_runs", on_delete=models.CASCADE)
    run_at = models.DateTimeField(auto_now_add=True)
    model_version = models.CharField(max_length=50, default="rf_v1")

    def __str__(self):
        return f"Prediction for {self.case.case_number} @ {self.run_at}"


class SuspectPrediction(models.Model):
    """Individual ranked suspect result belonging to a PredictionRun."""
    run = models.ForeignKey(PredictionRun, related_name="results", on_delete=models.CASCADE)
    suspect = models.ForeignKey(Suspect, on_delete=models.CASCADE)
    confidence_score = models.FloatField(help_text="Probability (0-1) from the ML model")
    rank = models.PositiveIntegerField()

    class Meta:
        ordering = ["rank"]

    def __str__(self):
        return f"{self.suspect} - {self.confidence_score:.2f}"
