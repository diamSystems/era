# Security Policy

## Supported Versions

Currently, only the latest version of Era is supported with security updates.

## Reporting a Vulnerability

If you discover a security vulnerability, please report it responsibly.

### How to Report

**Do not** open a public issue for security vulnerabilities.

Instead, send an email to: [INSERT SECURITY EMAIL]

Include:
- Description of the vulnerability
- Steps to reproduce
- Potential impact
- If applicable, a suggested fix

### What Happens Next

1. You will receive an acknowledgment within 48 hours
2. We will investigate the vulnerability
3. We will work on a fix
4. We will coordinate a release with you
5. We will publicly disclose the vulnerability once fixed

## Security Best Practices

### For Era Programs

- Always validate user input
- Be careful with file operations
- Use type checking to catch errors early
- Review generated C code if security is critical

### For Compiler Development

- Sanitize all user input
- Validate file paths before reading/writing
- Use safe string handling
- Review C code generation for security issues

## Known Security Considerations

- Era transpiles to C, which inherits C's security model
- The garbage collector manages memory automatically
- File I/O operations use standard C library functions
- No sandboxing or isolation is provided

## Dependencies

Era uses minimal dependencies:
- Python 3.9+ standard library
- GCC or Clang for C compilation

Keep these updated for security patches.
