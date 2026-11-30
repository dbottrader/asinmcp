import * as elliptic from 'elliptic';
import { sha256, addressFromPublicKey } from './crypto';

const EC = new elliptic.ec('secp256k1');

export class Wallet {
  constructor(
    public readonly name: string,
    public readonly privateKey: string, // hex
    public readonly publicKey: string,  // hex (uncompressed point)
    public readonly address: string,
  ) {}

  static generate(name = ''): Wallet {
    const key = EC.genKeyPair();
    const privateKey = key.getPrivate('hex');
    const publicKey = key.getPublic('hex');
    return new Wallet(name, privateKey, publicKey, addressFromPublicKey(publicKey));
  }

  /** Import from a previously exported private key. */
  static fromPrivateKey(privateKey: string, name = ''): Wallet {
    const key = EC.keyFromPrivate(privateKey, 'hex');
    const publicKey = key.getPublic('hex');
    return new Wallet(name, privateKey, publicKey, addressFromPublicKey(publicKey));
  }

  /** ECDSA sign the sha256 digest of `data`, returning a hex DER signature. */
  sign(data: string): string {
    const digest = sha256(data);
    const sig = EC.keyFromPrivate(this.privateKey).sign(digest);
    return sig.toDER('hex');
  }

  static verify(publicKey: string, data: string, signatureHex: string): boolean {
    try {
      const digest = sha256(data);
      const key = EC.keyFromPublic(publicKey, 'hex');
      return key.verify(digest, signatureHex);
    } catch {
      return false;
    }
  }
}
