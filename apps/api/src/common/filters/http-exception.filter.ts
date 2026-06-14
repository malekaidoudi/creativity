import { ExceptionFilter, Catch, ArgumentsHost, HttpException, HttpStatus } from '@nestjs/common';
import { Response } from 'express';

@Catch()
export class HttpExceptionFilter implements ExceptionFilter {
  catch(exception: any, host: ArgumentsHost) {
    const ctx = host.switchToHttp();
    const response = ctx.getResponse<Response>();

    const status = exception instanceof HttpException ? exception.getStatus() : HttpStatus.INTERNAL_SERVER_ERROR;

    let code = 'INTERNAL_SERVER_ERROR';
    let message = 'An unexpected error occurred';
    let details: any[] = [];

    if (exception instanceof HttpException) {
      const exceptionResponse = exception.getResponse();
      if (typeof exceptionResponse === 'string') {
        message = exceptionResponse;
      } else if (typeof exceptionResponse === 'object' && exceptionResponse !== null) {
        const resObj = exceptionResponse as any;
        code = resObj.code || exception.name || code;

        // Handle class-validator arrays
        if (Array.isArray(resObj.message)) {
          message = 'Validation failed';
          code = 'VALIDATION_ERROR';
          details = resObj.message.map((msg: string) => {
            const field = msg.split(' ')[0] || 'field';
            return { field, message: msg };
          });
        } else {
          message = resObj.message || message;
          details = resObj.details || details;
        }
      }
    } else if (exception instanceof Error) {
      message = exception.message;
      code = exception.name || code;
    }

    // Standardise code to UPPER_SNAKE_CASE (e.g. NotFoundException -> NOT_FOUND)
    if (code.endsWith('Exception')) {
      code = code.replace(/Exception$/, '');
    }
    code = code.replace(/([a-z0-9])([A-Z])/g, '$1_$2').toUpperCase();

    response.status(status).json({
      success: false,
      error: {
        code,
        message,
        details: details.length > 0 ? details : undefined,
      },
    });
  }
}
