from django.core.management.base import BaseCommand
from predictions.ml_utils import train_model


class Command(BaseCommand):
    help = "Trains the RandomForest suspect-prediction model on solved cases and saves it to ml_models/."

    def handle(self, *args, **options):
        self.stdout.write("Training suspect prediction model...")
        metrics = train_model(verbose=False)
        self.stdout.write(self.style.SUCCESS("Model trained and saved."))
        for k, v in metrics.items():
            self.stdout.write(f"  {k}: {v}")
