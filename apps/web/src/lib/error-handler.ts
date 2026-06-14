import axios from 'axios'

/**
 * Parses any thrown error (specifically Axios errors) and returns a user-friendly French message.
 */
export function getErrorMessage(error: unknown): string {
  if (!axios.isAxiosError(error)) {
    if (error instanceof Error) return error.message
    return 'Une erreur inattendue est survenue.'
  }

  // Network disconnect or connection timeouts
  if (error.code === 'ECONNABORTED' || !error.response) {
    return 'Connexion réseau impossible. Veuillez vérifier votre connexion internet.'
  }

  const status = error.response.status
  const serverMsg = error.response.data?.error?.message || error.response.data?.message

  if (serverMsg) return serverMsg

  switch (status) {
    case 400:
      return 'Requête invalide. Veuillez vérifier les données saisies.'
    case 401:
      return 'Session expirée ou non autorisée. Veuillez vous reconnecter.'
    case 403:
      return "Accès refusé. Vous n'avez pas les permissions requises pour cette action."
    case 404:
      return 'La ressource demandée est introuvable.'
    case 409:
      return 'Un conflit de données est survenu (ex: rendez-vous en double ou doublon).'
    case 422:
      return 'Données de formulaire incorrectes ou incomplètes.'
    case 500:
    case 502:
    case 503:
    case 504:
      return 'Une erreur interne du serveur est survenue. Veuillez réessayer plus tard.'
    default:
      return 'Une erreur inattendue est survenue.'
  }
}

/**
 * Handles API errors by mapping to a French error message and triggering an error toast message.
 */
export function handleApiError(
  error: unknown,
  toast: { error: (message: string) => void },
): void {
  const message = getErrorMessage(error)
  toast.error(message)
}
