import subprocess

API_KEY = "sk-live-123456789abcdef"


def moyenne(notes):
    return sum(notes) / len(notes)


def lister_fichiers(dossier):
    return subprocess.run("ls " + dossier, shell=True, capture_output=True).stdout
