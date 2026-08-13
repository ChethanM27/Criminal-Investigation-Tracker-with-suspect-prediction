from django.core.management.base import BaseCommand
from predictions.evaluation import run_full_evaluation


class Command(BaseCommand):
    help = (
        "Runs a rigorous evaluation of the suspect-prediction model: "
        "baseline comparison (RandomForest vs Logistic Regression vs k-NN) "
        "with stratified cross-validation, held-out test metrics, confusion "
        "analysis, and feature importance. Saves to ml_models/evaluation_report.json"
    )

    def add_arguments(self, parser):
        parser.add_argument("--cv-folds", type=int, default=5)

    def handle(self, *args, **options):
        report = run_full_evaluation(cv_folds=options["cv_folds"])

        self.stdout.write(self.style.SUCCESS("\n=== Dataset ==="))
        for k, v in report["dataset"].items():
            self.stdout.write(f"  {k}: {v}")

        self.stdout.write(self.style.SUCCESS("\n=== Baseline Model Comparison (5-fold CV accuracy) ==="))
        for name, res in report["baseline_comparison"].items():
            self.stdout.write(
                f"  {name}: {res['cv_mean_accuracy']:.1%} ± {res['cv_std_accuracy']:.1%} "
                f"(folds: {res['cv_fold_scores']})"
            )

        self.stdout.write(self.style.SUCCESS("\n=== Production Model (RandomForest) Held-Out Test ==="))
        pm = report["production_model"]
        self.stdout.write(f"  Accuracy: {pm['held_out_accuracy']:.1%}")
        self.stdout.write(f"  Top-3 accuracy: {pm['held_out_top3_accuracy']:.1%}")
        self.stdout.write(f"  Macro avg F1: {pm['macro_avg_f1']:.3f}")
        self.stdout.write(f"  Weighted avg F1: {pm['weighted_avg_f1']:.3f}")

        self.stdout.write(self.style.SUCCESS("\n=== Feature Importance ==="))
        for f in report["feature_importance"]:
            self.stdout.write(f"  {f['feature']}: {f['importance']:.1%}")

        self.stdout.write(self.style.SUCCESS(f"\n=== Top confusions (showing {len(report['top_confusions'])}) ==="))
        for c in report["top_confusions"][:5]:
            self.stdout.write(f"  {c['true_suspect']} confused with {c['predicted_suspect']} ({c['count']}x)")

        self.stdout.write(self.style.SUCCESS(f"\nFull report saved to ml_models/evaluation_report.json"))
