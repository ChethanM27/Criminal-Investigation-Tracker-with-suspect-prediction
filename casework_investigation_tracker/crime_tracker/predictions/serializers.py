from rest_framework import serializers


class WizardAnswersSerializer(serializers.Serializer):
    answers = serializers.DictField(child=serializers.CharField(allow_blank=True), required=True)
    case_id = serializers.IntegerField(required=False, allow_null=True)


class WizardConfirmSerializer(serializers.Serializer):
    case_id = serializers.IntegerField(required=True)
    suspect_id = serializers.IntegerField(required=True)
    justification = serializers.CharField(required=True, min_length=20, allow_blank=False)
    answers = serializers.DictField(child=serializers.CharField(allow_blank=True), required=False)
