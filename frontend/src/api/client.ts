import type { components } from './schema'



import type {



  LoginPayload,



  MessageResponse,



  RegisterPayload,



  RegisterResponse,



  TokenResponse,



} from '../types/auth'







export type HealthResponse = components['schemas']['HealthResponse']







const API_BASE_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'



export const API_V1_URL = `${API_BASE_URL}/api/v1`







interface FastApiErrorBody {



  detail?: string | Array<{ msg?: string }>



  title?: string



}







async function extractApiError(response: Response, fallback: string): Promise<string> {



  try {



    const data = (await response.json()) as FastApiErrorBody







    if (typeof data.detail === 'string' && data.detail.trim().length > 0) {



      return data.detail



    }







    if (Array.isArray(data.detail) && data.detail[0]?.msg) {



      return data.detail[0].msg



    }







    if (typeof data.title === 'string' && data.title.trim().length > 0) {



      return data.title



    }



  } catch {



    // Ignore non-JSON error bodies and use fallback



  }







  return fallback



}







export async function getHealth(): Promise<HealthResponse> {



  const response = await fetch(`${API_BASE_URL}/health`)







  if (!response.ok) {



    throw new Error(`Error al consultar la API: ${response.status}`)



  }







  return response.json() as Promise<HealthResponse>



}







export async function registerUser(payload: RegisterPayload): Promise<RegisterResponse> {



  const response = await fetch(`${API_V1_URL}/auth/register`, {



    method: 'POST',



    headers: {



      'Content-Type': 'application/json',



    },



    body: JSON.stringify(payload),



  })







  if (!response.ok) {



    const message = await extractApiError(



      response,



      `No se pudo completar el registro (${response.status})`,



    )



    throw new Error(message)



  }







  return response.json() as Promise<RegisterResponse>



}







export async function loginUser(payload: LoginPayload): Promise<TokenResponse> {



  const response = await fetch(`${API_V1_URL}/auth/login`, {



    method: 'POST',



    headers: {



      'Content-Type': 'application/json',



    },



    body: JSON.stringify(payload),



  })







  if (!response.ok) {



    const message = await extractApiError(



      response,



      `No se pudo iniciar sesiÃÂ³n (${response.status})`,



    )



    throw new Error(message)



  }







  return response.json() as Promise<TokenResponse>



}





export async function requestPasswordReset(email: string): Promise<MessageResponse> {

  const response = await fetch(`${API_V1_URL}/auth/password-reset/request`, {

    method: 'POST',

    headers: { 'Content-Type': 'application/json' },

    body: JSON.stringify({ email }),

  })

  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo solicitar el restablecimiento (${response.status})`))

  return response.json() as Promise<MessageResponse>

}



export async function confirmPasswordReset(token: string, newPassword: string): Promise<MessageResponse> {

  const response = await fetch(`${API_V1_URL}/auth/password-reset/confirm`, {

    method: 'POST',

    headers: { 'Content-Type': 'application/json' },

    body: JSON.stringify({ token, new_password: newPassword }),

  })

  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo restablecer la contraseÃ±a (${response.status})`))

  return response.json() as Promise<MessageResponse>

}



export async function requestEmailVerification(email: string): Promise<MessageResponse> {

  const response = await fetch(`${API_V1_URL}/auth/verify-email/request`, {

    method: 'POST',

    headers: { 'Content-Type': 'application/json' },

    body: JSON.stringify({ email }),

  })

  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo solicitar la verificaciÃ³n (${response.status})`))

  return response.json() as Promise<MessageResponse>

}



export async function confirmEmailVerification(token: string): Promise<MessageResponse> {

  const response = await fetch(`${API_V1_URL}/auth/verify-email/confirm`, {

    method: 'POST',

    headers: { 'Content-Type': 'application/json' },

    body: JSON.stringify({ token }),

  })

  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo verificar el correo (${response.status})`))

  return response.json() as Promise<MessageResponse>

}




export async function getGoogleChallenge(): Promise<{ nonce: string }> {
  const response = await fetch(`${API_V1_URL}/auth/google/challenge`, { method: 'POST' })
  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo iniciar Google (${response.status})`))
  return response.json() as Promise<{ nonce: string }>
}

export async function loginWithGoogle(credential: string, role?: 'talento' | 'empresa', nonce?: string): Promise<TokenResponse> {
  const response = await fetch(`${API_V1_URL}/auth/google`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ credential, ...(role ? { role } : {}), ...(nonce ? { nonce } : {}) }),
  })
  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo iniciar sesión con Google (${response.status})`))
  return response.json() as Promise<TokenResponse>
}

export async function linkGoogleAccount(credential: string, nonce: string, accessToken: string): Promise<MessageResponse> {
  const response = await fetch(`${API_V1_URL}/auth/google/link`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify({ credential, nonce }),
  })
  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo vincular Google (${response.status})`))
  return response.json() as Promise<MessageResponse>
}

export async function getLinkedProviders(accessToken: string): Promise<{ google_linked: boolean; password_configured: boolean }> {
  const response = await fetch(`${API_V1_URL}/auth/me/linked-providers`, {
    headers: { Authorization: `Bearer ${accessToken}` },
  })
  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo cargar métodos de acceso (${response.status})`))
  return response.json() as Promise<{ google_linked: boolean; password_configured: boolean }>
}

export async function setOrChangePassword(
  accessToken: string,
  payload: { current_password?: string; new_password: string },
): Promise<MessageResponse> {
  const response = await fetch(`${API_V1_URL}/auth/me/password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${accessToken}` },
    body: JSON.stringify(payload),
  })
  if (!response.ok) throw new Error(await extractApiError(response, `No se pudo actualizar la contraseña (${response.status})`))
  return response.json() as Promise<MessageResponse>
}
