/**
 * Vercel Edge Function - Alert Handler
 * This serverless function receives schema drift alerts and forwards them to your notification system
 */

export const config = {
  runtime: 'edge',
}

interface AlertPayload {
  type: string
  route: string
  expected_model: string
  validation_errors: Array<{
    type: string
    loc: string[]
    msg: string
    input?: any
  }>
  response_sample: Record<string, any>
  timestamp: string
  severity: string
}

interface SlackMessage {
  text: string
  blocks: Array<{
    type: string
    text?: {
      type: string
      text: string
    }
    fields?: Array<{
      type: string
      text: string
    }>
  }>
}

export default async function handler(req: Request) {
  // Only accept POST requests
  if (req.method !== 'POST') {
    return new Response('Method not allowed', { status: 405 })
  }

  try {
    const alert: AlertPayload = await req.json()

    // Format the alert message
    const alertMessage = formatAlertMessage(alert)

    // Send to Slack (if configured)
    const slackWebhook = process.env.SLACK_WEBHOOK_URL
    if (slackWebhook) {
      await sendToSlack(slackWebhook, alertMessage)
    }

    // Send to Discord (if configured)
    const discordWebhook = process.env.DISCORD_WEBHOOK_URL
    if (discordWebhook) {
      await sendToDiscord(discordWebhook, alertMessage)
    }

    // Log to console for development
    console.log('🚨 SCHEMA DRIFT ALERT')
    console.log(`Route: ${alert.route}`)
    console.log(`Expected Model: ${alert.expected_model}`)
    console.log(`Errors: ${alert.validation_errors.length}`)
    console.log('Details:', JSON.stringify(alert.validation_errors, null, 2))

    // Store in database (if configured)
    // await storeAlertInDatabase(alert)

    return new Response(
      JSON.stringify({
        success: true,
        message: 'Alert processed successfully',
        timestamp: new Date().toISOString(),
      }),
      {
        status: 200,
        headers: {
          'Content-Type': 'application/json',
        },
      }
    )
  } catch (error) {
    console.error('Error processing alert:', error)
    return new Response(
      JSON.stringify({
        success: false,
        error: 'Failed to process alert',
        details: error instanceof Error ? error.message : 'Unknown error',
      }),
      {
        status: 500,
        headers: {
          'Content-Type': 'application/json',
        },
      }
    )
  }
}

function formatAlertMessage(alert: AlertPayload): SlackMessage {
  const errorSummary = alert.validation_errors
    .map((err) => {
      const field = err.loc.join('.')
      return `• *${field}*: ${err.msg}`
    })
    .join('\n')

  const responseSample = JSON.stringify(alert.response_sample, null, 2)
    .split('\n')
    .slice(0, 10) // Limit to first 10 lines
    .join('\n')

  return {
    text: `🚨 Schema Drift Detected at ${alert.route}`,
    blocks: [
      {
        type: 'header',
        text: {
          type: 'plain_text',
          text: '🚨 API Schema Drift Detected',
        },
      },
      {
        type: 'section',
        fields: [
          {
            type: 'mrkdwn',
            text: `*Route:*\n${alert.route}`,
          },
          {
            type: 'mrkdwn',
            text: `*Expected Model:*\n${alert.expected_model}`,
          },
          {
            type: 'mrkdwn',
            text: `*Severity:*\n${alert.severity}`,
          },
          {
            type: 'mrkdwn',
            text: `*Timestamp:*\n${new Date(alert.timestamp).toLocaleString()}`,
          },
        ],
      },
      {
        type: 'section',
        text: {
          type: 'mrkdwn',
          text: `*Validation Errors (${alert.validation_errors.length}):*\n${errorSummary}`,
        },
      },
      {
        type: 'section',
        text: {
          type: 'mrkdwn',
          text: `*Response Sample:*\n\`\`\`json\n${responseSample}\n\`\`\``,
        },
      },
    ],
  }
}

async function sendToSlack(webhookUrl: string, message: SlackMessage) {
  try {
    const response = await fetch(webhookUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(message),
    })

    if (!response.ok) {
      throw new Error(`Slack API error: ${response.statusText}`)
    }
  } catch (error) {
    console.error('Failed to send to Slack:', error)
    throw error
  }
}

async function sendToDiscord(webhookUrl: string, message: SlackMessage) {
  try {
    // Convert Slack format to Discord format
    const discordMessage = {
      embeds: [
        {
          title: '🚨 API Schema Drift Detected',
          color: 0xff0000, // Red
          fields: message.blocks
            .filter((block) => block.fields)
            .flatMap((block) =>
              block.fields!.map((field) => ({
                name: field.text.split('\n')[0].replace(/\*/g, ''),
                value: field.text.split('\n').slice(1).join('\n'),
                inline: true,
              }))
            ),
          timestamp: new Date().toISOString(),
        },
      ],
    }

    const response = await fetch(webhookUrl, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(discordMessage),
    })

    if (!response.ok) {
      throw new Error(`Discord API error: ${response.statusText}`)
    }
  } catch (error) {
    console.error('Failed to send to Discord:', error)
    throw error
  }
}
